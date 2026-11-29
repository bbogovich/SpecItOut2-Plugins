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

# VP-11: the suite never writes the real query-log tables (~/.specitout/vault-log.sqlite). Every
# process it starts inherits a throwaway log file and a test actor, which stats and curation leave out.
import atexit  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402

if not os.environ.get("VG_LOG_DB"):
    _LOG_TMP = tempfile.mkdtemp(prefix="vault-test-log-")
    atexit.register(shutil.rmtree, _LOG_TMP, ignore_errors=True)
    os.environ["VG_LOG_DB"] = os.path.join(_LOG_TMP, "vault-log.sqlite")
os.environ.setdefault("SPECITOUT_ACTOR", "test:suite")
# 0.13: a capture starts a detached key-generation run; the suite never talks to a model server.
os.environ.setdefault("VG_ENRICH_AUTO", "0")
# Capture infers a note's project from the working directory (VP-7); the suite runs inside the
# SpecItOut repository, so give it a neutral one. Tests of the inference set their own.
if "VG_TEST_KEEP_PROJECT_DIR" not in os.environ:
    _CWD_TMP = tempfile.mkdtemp(prefix="vault-test-cwd-")
    atexit.register(shutil.rmtree, _CWD_TMP, ignore_errors=True)
    os.environ["CLAUDE_PROJECT_DIR"] = _CWD_TMP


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
