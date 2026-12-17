"""Read-only local client for the bundled AbletonMaxMCP Remote Script."""

import json
import secrets
import socket
import time
from contextlib import contextmanager

ADDRESS = ("127.0.0.1", 17611)
PROTOCOL = "AbletonMaxMCP/1"


class LiveError(Exception):
    """An expected error that can be shown to the MCP client."""


@contextmanager
def connection():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind(("127.0.0.1", 0))
            yield Live(sock)
    except OSError as exc:
        raise LiveError("Check the AbletonMaxMCP Control Surface and local UDP 17611.") from exc


class Live:
    def __init__(self, sock):
        self.sock = sock

    def _read(self, op, *args):
        token = secrets.token_hex(12)
        request = {"protocol": PROTOCOL, "id": token, "op": op, "args": args}
        self.sock.sendto(json.dumps(request, allow_nan=False).encode("utf-8"), ADDRESS)
        deadline = time.monotonic() + 2.0
        while (left := deadline - time.monotonic()) > 0:
            self.sock.settimeout(left)
            try:
                data, source = self.sock.recvfrom(65535)
            except (TimeoutError, ConnectionResetError):
                break
            if source != ADDRESS:
                continue
            try:
                reply = json.loads(data.decode("utf-8"))
            except (ValueError, RecursionError):
                continue
            if not isinstance(reply, dict) or reply.get("id") != token:
                continue
            if reply.get("protocol") != PROTOCOL:
                raise LiveError("Update the AbletonMaxMCP Remote Script to match this server.")
            if isinstance(reply.get("error"), str):
                raise LiveError(reply["error"])
            if not isinstance(reply.get("result"), dict):
                raise LiveError("Invalid reply from AbletonMaxMCP.")
            return reply["result"]
        raise LiveError(
            "No reply from Live. Select AbletonMaxMCP in Control Surface, open a Set "
            "and retry --check. See the README for setup."
        )

    def session(self):
        return self._read("session")

    def tracks(self, start, limit):
        return self._read("tracks", start, limit)

    def track(self, index):
        return self._read("track", index)

    def clips(self, index, view, start, limit):
        return self._read("clips", index, view, start, limit)

    def notes(self, index, slot, start, beats):
        return self._read("notes", index, slot, start, beats)

    def parameters(self, index, device, start, limit):
        return self._read("parameters", index, device, start, limit)
