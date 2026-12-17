"""Copy this directory into Live's User Library/Remote Scripts.

Runs inside Live 11+ with Live's bundled Python. No pip packages or worker
threads. Only update_display reads the Live object model.
"""

import json
import math
import socket

from _Framework.ControlSurface import ControlSurface

ADDRESS = ("127.0.0.1", 17611)
PROTOCOL = "AbletonMaxMCP/1"


def create_instance(c_instance):
    return AbletonMaxMCP(c_instance)


def _index(value, size, label):
    if type(value) is not int or not 0 <= value < size:
        raise ValueError(label + " index out of range.")
    return value


def _page(start, limit):
    if type(start) is not int or not 0 <= start <= 65535:
        raise ValueError("Invalid page start.")
    if type(limit) is not int or not 1 <= limit <= 128:
        raise ValueError("Invalid page limit.")
    return range(start, start + limit)


def _notes(clip, start, beats):
    if not clip.is_midi_clip:
        raise ValueError("This Session clip contains audio. Choose a MIDI clip.")
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in (start, beats)):
        raise ValueError("Invalid note range.")
    if not -8192 <= start <= 8192 or not 0 < beats <= 64:
        raise ValueError("Invalid note range.")
    data = clip.get_notes_extended(0, 128, float(start), float(beats))
    if len(data) > 512:
        raise ValueError("Over 512 notes. Use a shorter beat range.")
    notes = [
        {
            "pitch": int(n.pitch),
            "start": n.start_time,
            "duration": n.duration,
            "velocity": int(n.velocity),
            "muted": bool(n.mute),
        }
        for n in data
    ]
    return sorted(notes, key=lambda n: (n["start"], n["pitch"]))


def _query(song, op, args):
    tracks = song.tracks
    if op == "session" and not args:
        return {
            "tempo_bpm": song.tempo,
            "playing": bool(song.is_playing),
            "time_signature": [song.signature_numerator, song.signature_denominator],
            "tracks": len(tracks),
            "scenes": len(song.scenes),
        }
    if op == "tracks":
        page = _page(*args)
        return {
            "total": len(tracks),
            "tracks": [{"track_index": i, "name": tracks[i].name} for i in page if i < len(tracks)],
        }
    index = _index(args[0], len(tracks), "Track")
    track = tracks[index]
    if op == "track" and len(args) == 1:
        mixer = track.mixer_device
        return {
            "track_index": index,
            "name": track.name,
            "midi_input": bool(track.has_midi_input),
            "group": bool(track.is_foldable),
            "mute": bool(track.mute),
            "solo": bool(track.solo),
            "volume_raw": mixer.volume.value,
            "pan_raw": mixer.panning.value,
            "devices": [{"device_index": i, "name": d.name} for i, d in enumerate(track.devices)],
        }
    if op == "clips":
        _, view, start, limit = args
        page = _page(start, limit)
        if view == "session":
            clips = [(i, s.clip) for i, s in enumerate(track.clip_slots) if s.has_clip]
            rows = [
                {"slot_index": i, "name": c.name, "length_beats": c.length}
                for i, c in clips[page.start : page.stop]
            ]
        elif view == "arrangement":
            if not hasattr(track, "arrangement_clips"):
                raise ValueError("This version of Live does not expose Arrangement clips.")
            clips = track.arrangement_clips
            rows = [
                {
                    "clip_index": i,
                    "name": clips[i].name,
                    "length_beats": clips[i].length,
                    "start_beat": clips[i].start_time,
                }
                for i in page
                if i < len(clips)
            ]
        else:
            raise ValueError("Unknown clip view.")
        return {"track_index": index, "view": view, "total": len(clips), "clips": rows}
    if op == "notes":
        _, slot, start, beats = args
        slots = track.clip_slots
        cell = slots[_index(slot, len(slots), "Slot")]
        if not cell.has_clip:
            raise ValueError("No clip at this Session slot. Use list_clips first.")
        return {
            "track_index": index,
            "slot_index": slot,
            "unit": "quarter notes",
            "notes": _notes(cell.clip, start, beats),
        }
    if op == "parameters":
        _, device, start, limit = args
        devices = track.devices
        selected = devices[_index(device, len(devices), "Device")]
        params = selected.parameters
        return {
            "track_index": index,
            "device": selected.name,
            "device_index": device,
            "total": len(params),
            "parameters": [
                {"parameter_index": i, "name": params[i].name, "value_raw": params[i].value}
                for i in _page(start, limit)
                if i < len(params)
            ],
        }
    raise ValueError("Unsupported read request.")


class AbletonMaxMCP(ControlSurface):
    def __init__(self, c_instance):
        self._reader = None
        super().__init__(c_instance)
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind(ADDRESS)
            sock.setblocking(False)
        except OSError:
            sock.close()
            self.log_message("AbletonMaxMCP cannot bind 127.0.0.1:17611. Check other instances.")
            return
        self._reader = sock
        self.log_message("AbletonMaxMCP ready on 127.0.0.1:17611")

    def update_display(self):
        super().update_display()
        if self._reader is None:
            return
        # Bound the work per tick and never wait on the audio host.
        for _ in range(4):
            try:
                packet, source = self._reader.recvfrom(2048)
            except OSError:
                return
            if source[0] != ADDRESS[0] or len(packet) >= 2048:
                continue
            try:
                request = json.loads(packet.decode("utf-8"))
                if not isinstance(request, dict) or request.get("protocol") != PROTOCOL:
                    continue
                token = request.get("id")
                if not isinstance(token, str) or len(token) != 24:
                    continue
            except (ValueError, RecursionError):
                continue
            reply = {"protocol": PROTOCOL, "id": token}
            try:
                result = _query(self.song(), request["op"], request["args"])
                body = json.dumps(
                    dict(reply, result=result),
                    ensure_ascii=False,
                    allow_nan=False,
                    separators=(",", ":"),
                ).encode("utf-8")
                if len(body) > 60000:
                    raise ValueError("Reply too large. Use fewer beats or a smaller page.")
            except ValueError as exc:
                body = json.dumps(dict(reply, error=str(exc))).encode("utf-8")
            except Exception:  # noqa: BLE001 - never propagate Live object errors to the host
                body = json.dumps(
                    dict(reply, error="Live could not read that item. Refresh indices.")
                ).encode("utf-8")
            try:
                self._reader.sendto(body, source)
            except OSError:
                continue

    def disconnect(self):
        if self._reader is not None:
            self._reader.close()
            self._reader = None
        super().disconnect()
