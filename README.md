<p align="center">
  <img src="docs/banner.svg" width="100%" alt="Ableton Max MCP — a local connection from your MCP client to Ableton Live" />
</p>

<p align="center">
  <img alt="Python 3.11 or later" src="https://img.shields.io/badge/Python-3.11%2B-97f6d0?style=flat-square&amp;labelColor=1b2030" />
  <img alt="MCP over stdio" src="https://img.shields.io/badge/MCP-stdio-ac9cff?style=flat-square&amp;labelColor=1b2030" />
  <img alt="AbletonOSC on Live 11 and later" src="https://img.shields.io/badge/AbletonOSC-Live%2011%2B-ff996e?style=flat-square&amp;labelColor=1b2030" />
</p>

<p align="center">
  <strong>English</strong> · <a href="README.ko.md">한국어</a>
  <br/>
  <a href="#quickstart">Quick start</a> · <a href="#tools">Tools</a> · <a href="#midi">Make a MIDI clip</a> · <a href="#scope">Coverage</a> · <a href="#help">Troubleshooting</a>
</p>

# Ableton Max MCP

Ask your assistant about the Set open in Ableton Live. Find a clip, inspect the notes behind a chord, or check which effects are on a track. With file output enabled, you can also turn a suggested variation into a **new MIDI file** and drag it into Live.

> **Public preview · 0.1.0** — Seven tools read Live or report capabilities. An eighth tool can save MIDI files to a folder you choose. The server never changes your open Set.

### Try these prompts

| Explore | Ask your MCP client |
|---|---|
| Session | “What's the tempo and time signature? Which tracks have a clip in the third scene?” |
| MIDI | “Find my Keys track. Show the pitches and velocities in the first four beats of its first occupied Session slot.” |
| Sound | “List the devices on Keys, then show the exposed values for the first reverb.” |
| Write a variation | “Keep the rhythm, move the final note up two semitones and save a new MIDI file.” [Enable file output](#midi) first. |

<a id="quickstart"></a>

## Quick start

You need **Git**, [uv](https://docs.astral.sh/uv/getting-started/installation/) and an MCP client that supports stdio. The server uses Python 3.11+ and the official [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk). Live queries require **Ableton Live 11+** and the separate [AbletonOSC](https://github.com/ideoforms/AbletonOSC/tree/0ca68214bd62c9b5cb641ca34006cfd70ba94430) Remote Script. No Max for Live device, model weights or server API key are required.

### 1. Connect Live

1. [Download AbletonOSC](https://github.com/ideoforms/AbletonOSC/archive/0ca68214bd62c9b5cb641ca34006cfd70ba94430.zip) and extract it. Rename the folder containing `__init__.py` to `AbletonOSC`.
2. Place that folder under **User Library → Remote Scripts**. The result should be `Remote Scripts/AbletonOSC/__init__.py`. See [Ableton's installation guide](https://help.ableton.com/hc/en-us/articles/209072009-Installing-third-party-remote-scripts).
3. Restart Live. Under **Settings / Preferences → Link, Tempo & MIDI → Control Surface**, choose **AbletonOSC**. Open a Set.

The MCP server sends queries to `127.0.0.1:11000` and receives replies on UDP `11001`. AbletonOSC has its own network settings and supports writes from other OSC clients. Keep its ports on a trusted machine and restrict inbound access to localhost.

### 2. Check the connection

```sh
uvx --from git+https://github.com/udonsari0101/Ableton-Max-MCP.git ableton-max-mcp --check
```

The first run fetches the package and its dependencies. A successful check prints one JSON object and exits. For example, a stopped Set with three tracks and five scenes returns

```json
{"tempo_bpm":124.0,"time_signature":[4,4],"playing":false,"tracks":3,"scenes":5}
```

### 3. Add the server to your client

Merge the `ableton` entry into your client's existing MCP configuration. Leave out `--check` so the server stays available.

```json
{
  "mcpServers": {
    "ableton": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/udonsari0101/Ableton-Max-MCP.git",
        "ableton-max-mcp"
      ]
    }
  }
}
```

<details>
<summary><strong>Codex · TOML configuration</strong></summary>

```toml
[mcp_servers.ableton]
command = "uvx"
args = ["--from", "git+https://github.com/udonsari0101/Ableton-Max-MCP.git", "ableton-max-mcp"]
```

</details>

<details>
<summary><strong>Run from a local clone or pin a revision</strong></summary>

```sh
git clone https://github.com/udonsari0101/Ableton-Max-MCP.git
cd Ableton-Max-MCP
uv run ableton-max-mcp --check
```

For a local client configuration, use `uv` as the command with arguments `["--directory", "/absolute/path/to/Ableton-Max-MCP", "run", "ableton-max-mcp"]`. For a fixed Git revision, append `@<commit-sha>` to the URL ending in `.git` in the uvx configuration.

</details>

Restart the client and ask it to call `get_capabilities`, then `get_session_info`. The first checks server features without contacting Live. The second checks the bridge.

<a id="tools"></a>

## Tools

All indices start at **0**. The first track is `track_index=0`. An occupied clip in the third scene has `slot_index=2`, even when the first two slots are empty. Times use **quarter notes**, with beat zero at the origin.

| Tool | Inputs | What you get |
|---|---|---|
| `get_capabilities` | None | Transport, Live access, beat unit and file-output setting |
| `get_session_info` | None | Tempo, meter, playback state, track and scene counts |
| `list_tracks` | Page | Track indices and names, excluding returns and Main |
| `get_track_details` | `track_index` | MIDI input and group flags, mute, solo, raw volume and pan, top-level devices |
| `list_clips` | `track_index`, `view`, page | Occupied Session slots or Arrangement clips with names and lengths. Arrangement also includes start beats. |
| `read_midi_notes` | `track_index`, `slot_index`, `start`, `beats` | Pitch, start, duration, velocity and mute for notes starting in the Session clip range |
| `get_device_parameters` | `track_index`, `device_index`, page | Exposed parameter names, indices and raw values |
| `create_midi_file` | `notes`, `bpm` | Optional. Writes an editable clip and returns its filename, digest, note count and timing. |

- **Pages** use optional `start` (row offset, default 0) and `limit` (default 32, maximum 128). For `list_clips`, use `view="session"` (default) or `"arrangement"`.
- **Notes** use a clip-relative `start` (default 0) and `beats` (default 4, maximum 64). Calls return at most 512 notes. Narrow the range if it is too dense.
- **Indices** can change when tracks, clips or devices move. Refresh the list after editing the Set. Values are read sequentially, so a moving transport or automation can change between calls.

<a id="midi"></a>

## Make a MIDI clip

File creation is off by default. Create an output folder, then append `--midi-dir` and its **absolute path** to the server arguments. For example, replace the `args` array with the one below and restart the MCP client. This tool also works with Live closed.

```json
[
  "--from", "git+https://github.com/udonsari0101/Ableton-Max-MCP.git",
  "ableton-max-mcp", "--midi-dir", "D:/Music/MIDI"
]
```

Use a folder you control. On macOS, a path might be `/Users/you/Music/MIDI`. The client supplies notes, while the server chooses the filename inside the configured folder.

**Example** · Ask for C–E–G at 124 BPM, holding the G for two beats. These are the arguments to `create_midi_file`.

```json
{
  "bpm": 124,
  "notes": [
    {"pitch": 60, "start": 0, "duration": 1, "velocity": 90},
    {"pitch": 64, "start": 1, "duration": 1, "velocity": 84},
    {"pitch": 67, "start": 2, "duration": 2, "velocity": 78}
  ]
}
```

Drag the returned `clip-….mid` onto a MIDI track with an instrument. The file contains one track at 960 ticks per quarter note. Its last note ends at tick **3840**. Repeating the same clip reuses the identical file. If you edited that file in place, the server refuses to overwrite it.

<details>
<summary>File format and limits</summary>

- 1–4096 notes, MIDI pitches 0–127, integer velocities 1–127 (default 90), 20–400 BPM (default 120).
- Start at beat 0 or later and finish by beat 4096. A note must last at least one tick after rounding. Chords and adjacent repeated pitches are allowed. Overlapping notes of the same pitch are rejected.
- The writer accepts only pitch, start, duration and velocity. When using readback data, omit muted notes and remove the `muted` field. Rebase the start times if you want an excerpt to begin at zero. The writer does not copy devices, loops, pedal, expression or automation.

</details>

<a id="scope"></a>

## What's supported

| Area | Available in this preview | Outside this preview |
|---|---|---|
| Live Set | Session status, track and mixer inspection | Playback control, mixer changes, saving or reopening Sets |
| Clips | Session and Arrangement inventory, Session MIDI note readback | Arrangement note readback, direct clip creation, editing and deletion |
| Devices | Top-level device names and exposed parameter values | Rack traversal, loading instruments or plug-ins, changing parameters and automation |
| Files | Optional single-track MIDI creation | Reading arbitrary files, full project round trips, audio rendering and stems |

**Verification** · The public server was exercised on Windows with Python 3.13, real MCP stdio clients and the [AbletonOSC handlers](https://github.com/ideoforms/AbletonOSC/tree/0ca68214bd62c9b5cb641ca34006cfd70ba94430) against simulated Live objects. Checks covered tool discovery, OSC replies, validation, MIDI readback and repeat requests. A full session with the Live application and macOS compatibility still need verification.

<a id="help"></a>

## Troubleshooting

| Symptom | What to check |
|---|---|
| No reply to `/live/…` | Confirm the Control Surface is enabled, open a Set and run `--check`. For a single failing call, refresh indices and request fewer beats. Very large OSC replies may exceed a UDP packet. |
| UDP 11001 unavailable | Close the second OSC listener or duplicate MCP server. Only one reader can occupy the return port at a time. |
| The terminal appears idle | This is normal for stdio. Your client sends requests over stdin. Use `--check` for a one-shot test. |
| Client cannot find `uvx` | Use the absolute executable path reported by `where.exe uvx` or `command -v uvx`. |
| File tool missing | Ensure the folder exists, place `--midi-dir` after `ableton-max-mcp`, then restart the client. |

**Privacy** · The bridge runs locally. Your MCP client receives the returned data, including track names and notes. Check your client's model and data settings before opening a sensitive Set.

Independent community project. [AbletonOSC](https://github.com/ideoforms/AbletonOSC) is installed separately. This project is unaffiliated with Ableton.
