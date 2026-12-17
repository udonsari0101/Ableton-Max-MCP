"""Small, serialized AbletonOSC reader for the local machine."""

import math
import socket
import threading
import time
from contextlib import contextmanager

from pythonosc.osc_message import OscMessage, ParseError
from pythonosc.osc_message_builder import OscMessageBuilder

REQUEST = ("127.0.0.1", 11000)
REPLY = ("127.0.0.1", 11001)
_LOCK = threading.Lock()

# Keep the OSC vocabulary independent of user-provided strings.
_GET = {
    "song": {
        "tempo",
        "signature_numerator",
        "signature_denominator",
        "is_playing",
        "num_tracks",
        "num_scenes",
        "track_names",
    },
    "track": {
        "name",
        "has_midi_input",
        "is_foldable",
        "mute",
        "solo",
        "volume",
        "panning",
        "devices/name",
        "clips/name",
        "clips/length",
        "arrangement_clips/name",
        "arrangement_clips/length",
        "arrangement_clips/start_time",
    },
    "clip_slot": {"has_clip"},
    "clip": {"is_midi_clip", "notes"},
    "device": {"parameters/name", "parameters/value"},
}


class LiveError(Exception):
    """An expected error that can be reported to the MCP client."""


@contextmanager
def connection():
    # AbletonOSC has one fixed return port and no per-request IDs.
    with _LOCK, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.bind(REPLY)
        except OSError as exc:
            raise LiveError("UDP 11001 unavailable. Close other OSC clients and retry.") from exc
        try:
            yield Live(sock)
        except OSError as exc:
            raise LiveError(
                "Local OSC transport failed. Check AbletonOSC and ports 11000/11001."
            ) from exc


def _number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise LiveError("Invalid numeric response from AbletonOSC.")
    return value


def _flag(value):
    if value not in (False, True):
        raise LiveError("Invalid flag from AbletonOSC.")
    return bool(value)


def _zip(*columns):
    if len({len(c) for c in columns}) != 1:
        raise LiveError("Live returned inconsistent lists. Keep the Set stable and retry.")
    return zip(*columns)


class Live:
    def __init__(self, sock):
        self.sock = sock

    def _read(self, group, key, ids=(), args=()):
        if key not in _GET[group]:
            raise ValueError("Unsupported Live property")
        address = f"/live/{group}/get/{key}"
        message = OscMessageBuilder(address=address)
        for value in (*ids, *args):
            message.add_arg(value)
        self.sock.sendto(message.build().dgram, REQUEST)
        deadline = time.monotonic() + 1.5
        while (left := deadline - time.monotonic()) > 0:
            self.sock.settimeout(left)
            try:
                data, source = self.sock.recvfrom(65535)
            except TimeoutError:
                break
            if source != REQUEST:
                continue
            try:
                reply = OscMessage(data)
            except ParseError:
                continue
            if reply.address != address:
                continue
            values = reply.params
            if tuple(values[: len(ids)]) == ids:
                return values[len(ids) :]
        raise LiveError(
            f"No reply to {address}. Check AbletonOSC, the selected indices "
            "and the size of the requested range."
        )

    def _one(self, *query):
        values = self._read(*query)
        if len(values) != 1:
            raise LiveError("Expected one value from AbletonOSC.")
        return values[0]

    def _count(self, key):
        value = self._one("song", key)
        if type(value) is not int or value < 0:
            raise LiveError("Invalid Set size from AbletonOSC.")
        return value

    def _track(self, index):
        if not 0 <= index < self._count("num_tracks"):
            raise LiveError("Track index out of range. Use list_tracks first.")
        return (index,)

    def session(self):
        return {
            "tempo_bpm": _number(self._one("song", "tempo")),
            "time_signature": [
                _number(self._one("song", "signature_numerator")),
                _number(self._one("song", "signature_denominator")),
            ],
            "playing": _flag(self._one("song", "is_playing")),
            "tracks": self._count("num_tracks"),
            "scenes": self._count("num_scenes"),
        }

    def tracks(self, start, limit):
        count = self._count("num_tracks")
        end = min(count, start + limit)
        names = self._read("song", "track_names", args=(start, end)) if start < end else []
        if len(names) != max(0, end - start):
            raise LiveError("Track count changed. Retry list_tracks.")
        return {
            "total": count,
            "tracks": [{"track_index": i, "name": name} for i, name in enumerate(names, start)],
        }

    def track(self, index):
        ids = self._track(index)
        return {
            "track_index": index,
            "name": self._one("track", "name", ids),
            "midi_input": _flag(self._one("track", "has_midi_input", ids)),
            "group": _flag(self._one("track", "is_foldable", ids)),
            "mute": _flag(self._one("track", "mute", ids)),
            "solo": _flag(self._one("track", "solo", ids)),
            "volume_raw": _number(self._one("track", "volume", ids)),
            "pan_raw": _number(self._one("track", "panning", ids)),
            "devices": [
                {"device_index": i, "name": name}
                for i, name in enumerate(self._read("track", "devices/name", ids))
            ],
        }

    def clips(self, index, view, start, limit):
        ids = self._track(index)
        session = view == "session"
        group = "clips" if session else "arrangement_clips"
        names = self._read("track", group + "/name", ids)
        lengths = self._read("track", group + "/length", ids)
        starts = [None] * len(names) if session else self._read("track", group + "/start_time", ids)
        rows = []
        for i, (name, length, onset) in enumerate(_zip(names, lengths, starts)):
            if session and length is None:
                continue  # Preserve the slot number, including preceding empty slots.
            row = {"name": name, "length_beats": _number(length)}
            if session:
                row["slot_index"] = i
            else:
                row.update(clip_index=i, start_beat=_number(onset))
            rows.append(row)
        return {
            "track_index": index,
            "view": view,
            "total": len(rows),
            "clips": rows[start : start + limit],
        }

    def notes(self, index, slot, start, beats):
        self._track(index)
        ids = (index, slot)
        if slot >= self._count("num_scenes") or not _flag(self._one("clip_slot", "has_clip", ids)):
            raise LiveError("No clip at this Session slot. Use list_clips first.")
        if not _flag(self._one("clip", "is_midi_clip", ids)):
            raise LiveError("This Session clip contains audio. Choose a MIDI clip.")
        values = self._read("clip", "notes", ids, (0, 128, float(start), float(beats)))
        if len(values) % 5:
            raise LiveError("Incomplete MIDI note response.")
        if len(values) > 5 * 512:
            raise LiveError("Over 512 notes. Use a shorter beat range.")
        notes = []
        for i in range(0, len(values), 5):
            pitch, onset, duration, velocity, muted = values[i : i + 5]
            notes.append(
                {
                    "pitch": _number(pitch),
                    "start": _number(onset),
                    "duration": _number(duration),
                    "velocity": _number(velocity),
                    "muted": _flag(muted),
                }
            )
        return {
            "track_index": index,
            "slot_index": slot,
            "unit": "quarter notes",
            "notes": sorted(notes, key=lambda n: (n["start"], n["pitch"])),
        }

    def parameters(self, index, device, start, limit):
        ids = self._track(index)
        devices = self._read("track", "devices/name", ids)
        if device >= len(devices):
            raise LiveError("Device index out of range. Use get_track_details first.")
        pair = (index, device)
        names = self._read("device", "parameters/name", pair)
        values = self._read("device", "parameters/value", pair)
        rows = [
            {"parameter_index": i, "name": name, "value_raw": _number(value)}
            for i, (name, value) in enumerate(_zip(names, values))
        ]
        return {
            "track_index": index,
            "device": devices[device],
            "device_index": device,
            "total": len(rows),
            "parameters": rows[start : start + limit],
        }
