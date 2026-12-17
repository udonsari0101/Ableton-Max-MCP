"""Entry point for the stdio server and its read-only connection check."""

import argparse
import asyncio
import json
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated, Any, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations
from pydantic import Field

from .live import LiveError, connection
from .midi import Note, write_clip

Index = Annotated[int, Field(ge=0, le=65535, strict=True)]
Limit = Annotated[int, Field(ge=1, le=128, strict=True)]
READ = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)


@contextmanager
def live():
    try:
        with connection() as reader:
            yield reader
    except LiveError as exc:
        raise ToolError(str(exc)) from exc


def create_server(midi_dir: Path | None = None) -> MCPServer:
    server = MCPServer("Ableton Max MCP")

    @server.tool(annotations=READ)
    def get_capabilities() -> dict[str, Any]:
        """Report configured features without contacting Live. All indices start at zero."""
        return {
            "transport": "stdio",
            "bridge": "AbletonMaxMCP",
            "live_access": "read-only",
            "midi_file_output": midi_dir is not None,
            "index_base": 0,
            "beat_unit": "quarter note",
        }

    @server.tool(annotations=READ)
    def get_session_info() -> dict[str, Any]:
        """Check Live and read tempo, time signature, playback, track and scene counts."""
        with live() as reader:
            return reader.session()

    @server.tool(annotations=READ)
    def list_tracks(start: Index = 0, limit: Limit = 32) -> dict[str, Any]:
        """List track names and indices, excluding return tracks and the Main track."""
        with live() as reader:
            return reader.tracks(start, limit)

    @server.tool(annotations=READ)
    def get_track_details(track_index: Index) -> dict[str, Any]:
        """Read a track's mixer values, input type, group flag and top-level devices."""
        with live() as reader:
            return reader.track(track_index)

    @server.tool(annotations=READ)
    def list_clips(
        track_index: Index,
        view: Literal["session", "arrangement"] = "session",
        start: Index = 0,
        limit: Limit = 32,
    ) -> dict[str, Any]:
        """List occupied Session slots or Arrangement clips. Start is a row offset."""
        with live() as reader:
            return reader.clips(track_index, view, start, limit)

    @server.tool(annotations=READ)
    def read_midi_notes(
        track_index: Index,
        slot_index: Index,
        start: Annotated[float, Field(ge=-8192, le=8192)] = 0,
        beats: Annotated[float, Field(gt=0, le=64)] = 4,
    ) -> dict[str, Any]:
        """Read Session MIDI note starts in a clip-relative range, up to 512 notes."""
        with live() as reader:
            return reader.notes(track_index, slot_index, start, beats)

    @server.tool(annotations=READ)
    def get_device_parameters(
        track_index: Index, device_index: Index, start: Index = 0, limit: Limit = 32
    ) -> dict[str, Any]:
        """Read exposed names and raw values from a top-level track device."""
        with live() as reader:
            return reader.parameters(track_index, device_index, start, limit)

    if midi_dir is not None:

        @server.tool(
            annotations=ToolAnnotations(
                read_only_hint=False,
                destructive_hint=False,
                idempotent_hint=True,
                open_world_hint=False,
            )
        )
        def create_midi_file(
            notes: Annotated[list[Note], Field(min_length=1, max_length=4096)],
            bpm: Annotated[float, Field(ge=20, le=400)] = 120,
        ) -> dict[str, Any]:
            """Save a .mid to the configured folder. Use only on request.
            Give explicit notes in quarter beats. Identical clips reuse their file.
            """
            try:
                return write_clip(midi_dir, notes, bpm)
            except ValueError as exc:
                raise ToolError(str(exc)) from exc
            except OSError as exc:
                raise ToolError("Cannot write MIDI. Check --midi-dir and permissions.") from exc

    return server


async def self_test(midi_dir):
    """Exercise the actual stdio entry point without requiring a Live session."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    args = ["-I", "-m", "ableton_max_mcp.server"]
    if midi_dir:
        args.extend(["--midi-dir", str(midi_dir)])
    params = StdioServerParameters(command=sys.executable, args=args)
    async with (
        asyncio.timeout(30),
        stdio_client(params) as (read, write),
        ClientSession(read, write) as client,
    ):
        await client.initialize()
        tools = sorted(t.name for t in (await client.list_tools()).tools)
        result = await client.call_tool("get_capabilities", {})
        if result.is_error or not result.structured_content or len(tools) != 7 + bool(midi_dir):
            raise RuntimeError("MCP self-test failed")
        return {"stdio": "ok", "tools": tools, "capabilities": result.structured_content}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    checks = parser.add_mutually_exclusive_group()
    checks.add_argument("--check", action="store_true", help="Read session info as JSON and exit")
    checks.add_argument("--self-test", action="store_true", help="Test MCP stdio without Live")
    parser.add_argument(
        "--midi-dir",
        type=Path,
        metavar="DIRECTORY",
        help="Enable new MIDI files in an existing absolute directory",
    )
    args = parser.parse_args()
    if args.midi_dir is not None:
        if not args.midi_dir.is_absolute() or not args.midi_dir.is_dir():
            parser.error("--midi-dir must be an existing absolute directory")
        args.midi_dir = args.midi_dir.resolve(strict=True)
    if args.self_test:
        print(json.dumps(asyncio.run(self_test(args.midi_dir))))
        return
    if args.check:
        try:
            with connection() as reader:
                print(json.dumps(reader.session()))
        except LiveError as exc:
            parser.exit(1, f"{exc}\n")
        return
    create_server(args.midi_dir).run(transport="stdio")


if __name__ == "__main__":
    main()
