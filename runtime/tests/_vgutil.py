"""Shared helpers for the vault tests: run the Python vg as a subprocess, and a local
HTTP receiver that records telemetry POSTs."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

PY_ROOT = Path(__file__).resolve().parent.parent
REPO = PY_ROOT.parent
sys.path.insert(0, str(PY_ROOT))


def run_vg(args, env=None, timeout=30):
    # Tests never write the real ~/.claude/specitout/logs: logging is off unless the
    # caller supplies its own VG_LOG_DIR (R-TEL-005 tests do).
    e = {**os.environ, "PYTHONPATH": str(PY_ROOT), "VG_LOG_ENABLED": "0", **(env or {})}
    if (env or {}).get("VG_LOG_DIR") and "VG_LOG_ENABLED" not in (env or {}):
        e["VG_LOG_ENABLED"] = "1"
    started = time.monotonic()
    p = subprocess.run([sys.executable, "-m", "specitout.vault", *args], capture_output=True,
                       text=True, env=e, timeout=timeout)
    return p, (time.monotonic() - started) * 1000


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Receiver:
    def __init__(self, port=0):
        events = self.events = []

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("content-length") or 0))
                try:
                    events.append({"url": self.path, "method": "POST", "json": json.loads(body)})
                except ValueError:
                    events.append({"url": self.path, "method": "POST", "json": None, "raw": body})
                self.send_response(204)
                self.end_headers()

        self.server = HTTPServer(("127.0.0.1", port), H)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
