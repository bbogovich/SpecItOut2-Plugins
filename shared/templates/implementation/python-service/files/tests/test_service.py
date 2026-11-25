import json
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, "src")
from {{pkg}} import service  # noqa: E402


class HealthTests(unittest.TestCase):
    def test_health(self):
        srv = service.serve(0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{srv.server_port}/health") as r:
                self.assertEqual(json.load(r)["status"], "ok")
        finally:
            srv.shutdown()


if __name__ == "__main__":
    unittest.main()
