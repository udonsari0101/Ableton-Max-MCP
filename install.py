"""Set up a local, self-contained Ableton Max MCP checkout with Python 3.11+."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

if sys.version_info < (3, 11):  # noqa: UP036 - runs before project installation
    raise SystemExit("Use Python 3.11 or newer to run install.py.")

import tomllib

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv-mcp"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
SOURCE = ROOT / "src" / "ableton_max_mcp"
BRIDGE = SOURCE / "AbletonMaxMCP" / "__init__.py"
MARKER = ENV / ".ableton-max-mcp"


def user_library():
    """Use an existing default library only. Do not guess a moved library."""
    if os.name == "nt":
        import ctypes

        documents = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, documents) == 0:
            return Path(documents.value) / "Ableton" / "User Library"
        return Path.home() / "Documents" / "Ableton" / "User Library"
    return Path.home() / "Music" / "Ableton" / "User Library"


def client_file(client, path):
    if client == "manual":
        if path:
            raise ValueError("Choose --client json or codex for --config.")
        return None
    if path:
        return path.expanduser().absolute()
    if client == "codex":
        return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"
    if client == "claude-desktop":
        if os.name == "nt":
            parent = Path(os.environ["APPDATA"])
        elif sys.platform == "darwin":
            parent = Path.home() / "Library" / "Application Support"
        else:
            raise ValueError("Specify the Claude Desktop config file with --config.")
        return parent / "Claude" / "claude_desktop_config.json"
    raise ValueError("Use --config with the path to a JSON file using mcpServers.")


def unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON keys. Resolve them without deleting other settings.")
    return result


def merge(client, raw, entry):
    text = raw.decode("utf-8-sig")
    is_codex = client == "codex"
    key = "mcp_servers" if is_codex else "mcpServers"
    if is_codex:
        current = tomllib.loads(text)
    else:
        current = json.loads(text, object_pairs_hook=unique_keys) if text.strip() else {}
    if not isinstance(current, dict) or not isinstance(current.get(key, {}), dict):
        raise TypeError("Expected a configuration object with a " + key + " table.")
    servers = current.setdefault(key, {})
    if "ableton" in servers:
        old = servers["ableton"]
        if isinstance(old, dict) and all(old.get(k) == v for k, v in entry.items()):
            if old.get("enabled", True) is False or old.get("disabled") is True:
                raise ValueError("The matching ableton entry is disabled. Check client settings.")
            return raw
        raise ValueError(
            "A different 'ableton' entry exists. Review it first. "
            "Use --client manual to print the new entry without changing your client."
        )
    servers["ableton"] = entry
    if is_codex:
        updated = text + "\n[mcp_servers.ableton]\n"
        for name, value in entry.items():
            updated += name + " = " + json.dumps(value, ensure_ascii=False) + "\n"
        if tomllib.loads(updated) != current:
            raise ValueError("Could not preserve the existing TOML settings.")
    else:
        updated = json.dumps(current, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    return updated.encode("utf-8")


def save_config(path, before, after):
    """Back up an existing config, then replace only if it is still the one we read."""
    if before == after:
        return "unchanged"
    path.parent.mkdir(parents=True, exist_ok=True)
    if before is not None:
        with tempfile.NamedTemporaryFile(
            dir=path.parent, prefix=path.name + ".before-ableton-", suffix=".bak", delete=False
        ) as backup:
            backup.write(before)
        print("Backup:", backup.name)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        stream.write(after)
    try:
        if path.is_symlink() or (path.read_bytes() if path.exists() else None) != before:
            raise ValueError("Client config changed during setup. Rerun to use the latest file.")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
    return "registered"


def prepare_server():
    digest = sha256()
    for path in [ROOT / "pyproject.toml", *sorted(SOURCE.rglob("*.py"))]:
        digest.update(path.relative_to(ROOT).as_posix().encode())
        digest.update(path.read_bytes())
    if ENV.exists() and (ENV.is_symlink() or not MARKER.is_file()):
        raise ValueError("Unrecognized .venv-mcp directory. Choose a clean checkout.")
    if not ENV.exists():
        ENV.mkdir()
        MARKER.touch()
    if not PYTHON.is_file():
        subprocess.run([sys.executable, "-I", "-m", "venv", str(ENV)], check=True)
    if not (MARKER.read_text() == digest.hexdigest() and (ENV / "pyvenv.cfg").is_file()):
        subprocess.run(
            [
                str(PYTHON),
                "-I",
                "-m",
                "pip",
                "--disable-pip-version-check",
                "--no-input",
                "install",
                str(ROOT),
            ],
            check=True,
        )
    return digest.hexdigest()


def install(args):
    if args.check:
        if not PYTHON.is_file() or not MARKER.is_file():
            raise ValueError("Run install.py to install the server first.")
        raise SystemExit(
            subprocess.call([str(PYTHON), "-I", "-m", "ableton_max_mcp.server", "--check"])
        )
    library = (args.user_library or user_library()).expanduser().absolute()
    if not library.is_dir() or library.name.lower() == "remote scripts":
        raise ValueError(
            "Pass the existing Live User Library folder via --user-library, "
            "not the Remote Scripts subfolder."
        )
    target = library / "Remote Scripts" / "AbletonMaxMCP" / "__init__.py"
    source = BRIDGE.read_bytes()
    if target.parent.is_symlink() or target.is_symlink():
        raise ValueError("Refusing to replace a linked Remote Script.")
    if target.parent.exists() and (not target.is_file() or target.read_bytes() != source):
        raise ValueError(
            "A different AbletonMaxMCP folder exists. Back it up and move it "
            "outside Remote Scripts before installing this version."
        )
    entry = {"command": str(PYTHON), "args": ["-I", "-m", "ableton_max_mcp.server"]}
    if args.midi_dir:
        output = args.midi_dir.expanduser()
        if not output.is_absolute() or not output.is_dir():
            raise ValueError("Pass an existing absolute folder to --midi-dir.")
        entry["args"].extend(["--midi-dir", str(output.resolve())])
    path = client_file(args.client, args.config)
    if path:
        if path.is_symlink():
            raise ValueError("Specify the actual client configuration file, not a symlink.")
        before = path.read_bytes() if path.exists() else None
        after = merge(args.client, before or b"", entry)
        print("Client configuration:", path)
    print("Remote Script:", target)
    print("Server:", json.dumps({"mcpServers": {"ableton": entry}}, ensure_ascii=False))
    if args.dry_run:
        print("Preview only. No files written.")
        return
    digest = prepare_server()
    subprocess.run([entry["command"], *entry["args"], "--self-test"], check=True)
    if MARKER.read_text() != digest:
        MARKER.write_text(digest)
    if not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(source)
    if target.read_bytes() != source:
        raise ValueError("Could not verify the installed Remote Script.")
    if path:
        print("Client:", save_config(path, before, after))
    else:
        print("Manual mode. Register the printed server entry in your MCP client.")
    print("Restart Live and select AbletonMaxMCP in a free Control Surface row.")
    print("Reload the MCP client. Test Live with: python install.py --check")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--client",
        choices=("manual", "codex", "claude-desktop", "json"),
        default="manual",
        help="default: print settings only for client registration",
    )
    parser.add_argument("--config", type=Path, help="explicit client config file")
    parser.add_argument("--user-library", type=Path, help="existing Ableton User Library")
    parser.add_argument("--midi-dir", type=Path, help="opt in to MIDI output in an existing folder")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="preview without installing")
    mode.add_argument(
        "--check", action="store_true", help="only test the installed Live connection"
    )
    try:
        install(parser.parse_args())
    except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, "Setup failed: " + str(exc) + "\n")
