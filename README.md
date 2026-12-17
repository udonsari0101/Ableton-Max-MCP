<p align="center">
  <img src="docs/banner.svg" width="100%" alt="Ableton Max MCP — a local connection from your MCP client to Ableton Live" />
</p>

<p align="center">
  <img alt="Python 3.11 or later" src="https://img.shields.io/badge/Python-3.11%2B-97f6d0?style=flat-square&amp;labelColor=1b2030" />
  <img alt="MCP over stdio" src="https://img.shields.io/badge/MCP-stdio-ac9cff?style=flat-square&amp;labelColor=1b2030" />
  <img alt="Bundled Remote Script for Live 11 and later" src="https://img.shields.io/badge/Live%20Bridge-Live%2011%2B-ff996e?style=flat-square&amp;labelColor=1b2030" />
</p>

<p align="center">
  <strong>English</strong> · <a href="README.ko.md">한국어</a>
  <br/>
  <a href="#quickstart">Quick start</a> · <a href="#tools">Tools</a> · <a href="#midi">Make a MIDI clip</a> · <a href="#scope">Coverage</a> · <a href="#help">Troubleshooting</a>
</p>

# Ableton Max MCP

Inspect the Set open in Live from your AI assistant. Find clips, read MIDI notes and check devices. Optionally save a new MIDI file. **One repository includes both the MCP server and the Live Remote Script.**

<a id="quickstart"></a>

## Set up with one prompt

Copy this into a coding agent with terminal access **on the computer running Live**. You can skip the manual instructions.

```text
Install https://github.com/udonsari0101/Ableton-Max-MCP for the MCP client I’m using.
Keep a permanent copy in a user-owned folder. Detect the client, Python 3.11+ and my actual Live User Library.
Read python install.py --help, choose the right client options, preview with --dry-run, then run the actual installation.
For an unsupported client use --client manual and merge the printed stdio entry using the client’s supported method.
Preserve my settings and other scripts. Keep MIDI file output off. Don’t edit a Set or close Live.
Check the stdio self-test and run python install.py --check separately. If available, call get_session_info.
Report what passed and only the steps I still need to do, including any Control Surface selection or client restart.
```

> **One Live setting** · After installation, restart Live and select **AbletonMaxMCP** in an unused **Control Surface** row under **Settings / Preferences → Link, Tempo & MIDI**. Reload the MCP client. The installer leaves Live’s preferences alone.

**Public preview · 0.2.0** · Seven tools report capabilities or read Live. An eighth saves MIDI files when enabled. The server never edits your open Set.

### Try these prompts

| Explore | Ask your MCP client |
|---|---|
| Session | “What's the tempo and time signature? Which tracks have a clip in the third scene?” |
| MIDI | “Find my Keys track. Show the pitches and velocities in the first four beats of its first occupied Session slot.” |
| Sound | “List the devices on Keys, then show the exposed values for the first reverb.” |
| Write a variation | “Keep the rhythm, move the final note up two semitones and save a new MIDI file.” [Enable file output](#midi) first. |

<a id="manual"></a>

## Manual setup

Use **Live 11+** and **Python 3.11+** with `venv` and `pip`. The first installation downloads Python packages, including the [official MCP SDK](https://github.com/modelcontextprotocol/python-sdk). No other GitHub project, Max for Live device, API key or separate bridge is required.

### 1. Get a local copy

[Download ZIP](https://github.com/udonsari0101/Ableton-Max-MCP/archive/refs/heads/main.zip), extract it into a permanent folder and open a terminal there. If you prefer Git, run

```sh
git clone https://github.com/udonsari0101/Ableton-Max-MCP.git
cd Ableton-Max-MCP
```

### 2. Run the installer for one client

Use `py -3.13` on Windows if Python 3.13 is installed, or `python3` on macOS, in place of `python` if needed. For Codex, preview and install with

```sh
python install.py --client codex --dry-run
python install.py --client codex
```

| Client | Arguments after `python install.py` |
|---|---|
| Codex | `--client codex` · uses `$CODEX_HOME/config.toml` or `~/.codex/config.toml` |
| Claude Desktop | `--client claude-desktop` · uses the [desktop configuration file](https://modelcontextprotocol.io/docs/develop/connect-local-servers) on Windows or macOS |
| Other clients using strict JSON with `mcpServers` | `--client json --config "/path/to/mcp.json"` · supply the actual file |
| Other stdio clients | `--client manual` · install and print the command and arguments for your client |

A custom User Library needs `--user-library "/path/to/User Library"` on both commands. Point to the existing library, one level above `Remote Scripts`. By default, setup checks the Windows Documents folder or macOS Music folder under `Ableton/User Library`. [Live installation guide](https://help.ableton.com/hc/en-us/articles/209072009-Installing-third-party-remote-scripts)

The installer creates `.venv-mcp` inside the checkout, runs a real stdio test and copies [the bundled script](src/ableton_max_mcp/AbletonMaxMCP/__init__.py) to `Remote Scripts/AbletonMaxMCP/__init__.py`. It backs up an existing client file before adding `ableton`, skips matching entries and stops on conflicts. Keep the checkout in place. Manual mode leaves the client file untouched.

### 3. Activate Live and verify

Restart Live, select **AbletonMaxMCP** as described above and open a Set. Then run

```sh
python install.py --check
```

The installer's `"stdio": "ok"` means the local server answered. The separate Live check should print your actual Set details, for example

```json
{"tempo_bpm":124.0,"playing":false,"time_signature":[4,4],"tracks":3,"scenes":5}
```

Reload your client and ask it to call `get_capabilities` and `get_session_info`. The first works even with Live closed.

<details>
<summary>Upgrading from 0.1 or registering the client yourself</summary>

Version 0.2 includes its own Remote Script. Select **AbletonMaxMCP** in Live. Other control surfaces can stay installed. If you already have an `ableton` entry pointing to `uvx`, run `python install.py --client manual`. Back up your config and replace only the old command and arguments with the ones printed by the installer. Preserve any intentional output folder.

For a Codex entry use the exact absolute Python path printed on your machine. This example assumes the default read-only mode.

```toml
[mcp_servers.ableton]
command = "/absolute/path/to/Ableton-Max-MCP/.venv-mcp/bin/python"
args = ["-I", "-m", "ableton_max_mcp.server"]
```

On Windows the executable is `.venv-mcp/Scripts/python.exe`. Never put `--check` or `--self-test` in the persistent server arguments.

</details>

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

File creation is off by default. You can pass `--midi-dir` with an existing absolute directory at first install. To enable it later, edit the client entry. Create an output folder, then append `--midi-dir` and its **absolute path** to the server arguments. For example, replace the `args` array with the one below and restart the MCP client. This tool also works with Live closed.

```json
[
  "-I", "-m", "ableton_max_mcp.server",
  "--midi-dir", "D:/Music/MIDI"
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

**Verification** · Tested on Windows with Python 3.13, real MCP stdio clients and the installed Remote Script running against simulated Live objects. Checks covered setup, repeat installation, configuration conflicts, Live queries and MIDI readback. An actual Live session and macOS remain unverified.

<a id="help"></a>

## Troubleshooting

| Symptom | What to check |
|---|---|
| User Library missing | Check the path in Live’s Library settings, then pass `--user-library`. |
| Control Surface missing | Verify `User Library/Remote Scripts/AbletonMaxMCP/__init__.py`, then restart Live. Avoid a second nested folder. |
| No reply from Live | Open a Set, check the selected Control Surface and try `python install.py --check`. Only one copy of the script can bind UDP 17611. |
| Client has no tools | Reload the client. Check the printed absolute path still exists. In manual mode, register the printed entry first. |
| Setup reports a conflict | Review the existing entry or script. Use manual mode for client conflicts. Move a conflicting script to a safe backup location before replacing it. |
| Reply too large | Request fewer rows or a shorter clip range. |

**Privacy** · The script listens only on `127.0.0.1:17611` over UDP. Other local processes can request the same read-only data. Your MCP client receives track names, notes and other requested values. Check its model and data settings before opening sensitive Sets.

Independent community project. This project is unaffiliated with Ableton.
