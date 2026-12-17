"""Opt-in, single-track Standard MIDI File creation. No access to Live."""

import io
from hashlib import sha256
from pathlib import Path

import mido
from pydantic import BaseModel, ConfigDict, Field

PPQ = 960


class Note(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)

    pitch: int = Field(ge=0, le=127)
    start: float = Field(ge=0, lt=4096, description="Start in quarter notes from beat zero.")
    duration: float = Field(gt=0, le=4096, description="Length in quarter notes.")
    velocity: int = Field(ge=1, le=127, default=90)


def write_clip(directory: Path, notes: list[Note], bpm: float) -> dict:
    """Validate the complete clip before creating a new file."""
    events = []
    ends = {}
    for n in sorted(notes, key=lambda item: item.start):
        start = round(n.start * PPQ)
        end = round((n.start + n.duration) * PPQ)
        if end <= start or end > 4096 * PPQ:
            raise ValueError("Each note must span at least one tick and finish by beat 4096.")
        if start < ends.get(n.pitch, 0):
            raise ValueError(f"Overlapping notes on pitch {n.pitch}. Shorten the earlier note.")
        ends[n.pitch] = end
        events.extend([(start, 1, n.pitch, n.velocity), (end, 0, n.pitch, 0)])

    midi = mido.MidiFile(type=0, ticks_per_beat=PPQ)
    track = midi.add_track("MIDI Clip")
    track.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))
    last = 0
    for tick, on, pitch, velocity in sorted(events):  # note-off before a retrigger
        track.append(
            mido.Message(
                "note_on" if on else "note_off", note=pitch, velocity=velocity, time=tick - last
            )
        )
        last = tick
    buffer = io.BytesIO()
    midi.save(file=buffer)
    data = buffer.getvalue()
    digest = sha256(data).hexdigest()
    path = directory / f"clip-{digest[:20]}.mid"
    try:
        with path.open("xb") as out:
            out.write(data)
        created = True
    except FileExistsError:
        if (
            path.is_symlink()
            or not path.is_file()
            or path.stat().st_size != len(data)
            or path.read_bytes() != data
        ):
            raise ValueError("An existing file differs. Move it or choose another output folder.")
        created = False
    return {
        "filename": path.name,
        "sha256": digest,
        "created": created,
        "note_count": len(notes),
        "ticks_per_beat": PPQ,
        "end_tick": last,
    }
