"""Served queries publish telemetry too, tagged via:serve."""

import json
import os
import subprocess
import sys
import time
import unittest
import urllib.request

from _vgutil import PY_ROOT, Receiver, free_port


class ServeTelemetryTests(unittest.TestCase):
    def test_served_context_publishes(self):
        sink = Receiver()
        serve_port = free_port()
        env = {**os.environ, "PYTHONPATH": str(PY_ROOT), "VG_MONITOR_PORT": str(sink.port), "VG_MONITOR_ENABLED": "1", "VG_LOG_ENABLED": "0"}
        srv = subprocess.Popen([sys.executable, "-m", "specitout.vault", "serve", "--port", str(serve_port)],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
        try:
            body = None
            for _ in range(50):
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{serve_port}/context?q=vault%20graph&limit=5") as resp:
                        status, body = resp.status, json.loads(resp.read())
                    break
                except OSError:
                    time.sleep(0.1)
            time.sleep(0.5)
        finally:
            srv.terminate()
            out, err = srv.communicate(timeout=10)
            sink.close()
        self.assertEqual(status, 200)
        self.assertIsInstance(body.get("matches"), list)
        q = next((e["json"] for e in sink.events if (e["json"] or {}).get("event") == "query"), None)
        self.assertIsNotNone(q, f"got {len(sink.events)} events")
        self.assertEqual(q["command"], "context")
        self.assertEqual(q["arguments"]["via"], "serve")
        self.assertGreater(q["resultCount"], 0)
        self.assertEqual(q["resultCount"], len(q["results"]))
        for line in (out + err).splitlines():
            if line.strip():
                json.loads(line)  # stdout stays clean JSON lines


if __name__ == "__main__":
    unittest.main()
