"""Daily vault event logs — R-TEL-005 (write) and R-TEL-006 (7-day retention).

Uses a temporary vault, database and log directory throughout; the real vault and the real
~/.claude/specitout/logs are never touched.
"""

from __future__ import annotations

import json
import re
import os
import shutil
import stat
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from _vgutil import run_vg


class LogTestBase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="vg-logs-"))
        self.vault = self.tmp / "vault"
        (self.vault / "Areas").mkdir(parents=True)
        (self.vault / "Areas" / "graph.md").write_text(
            "---\ntitle: Graph traversal\ntype: toolchain\nkeywords: [vault]\n---\n\n"
            "Weighted graph traversal decays relevance along the path.\n")
        self.logs = self.tmp / "logs"
        self.env = {"VG_VAULT": str(self.vault), "VG_DB": str(self.tmp / "db.sqlite"),
                    "VG_LOG_DIR": str(self.logs), "VG_MONITOR_ENABLED": "0"}
        p, _ = run_vg(["index", "--full"], self.env)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def tearDown(self):
        if self.logs.exists():
            os.chmod(self.logs, stat.S_IRWXU)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def today_file(self) -> Path:
        return self.logs / f"vault-{date.today().isoformat()}.jsonl"

    def events(self) -> list[dict]:
        f = self.today_file()
        return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []


class TestWrite(LogTestBase):
    def test_query_appends_one_line_named_by_local_date(self):
        p, _ = run_vg(["context", "graph traversal"], self.env)
        self.assertEqual(p.returncode, 0)
        self.assertTrue(self.today_file().exists(), "today's log named by the LOCAL date")
        ev = self.events()
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0]["event"], "query")
        self.assertEqual(ev[0]["command"], "context")
        for key in ("ts", "vgVersion", "pid", "arguments", "queryString", "resultCount", "results"):
            self.assertIn(key, ev[0], "log line carries the telemetry payload")

    def test_capture_appends_note_created(self):
        p, _ = run_vg(["memory", "Relevance decays along paths", "--why", "Bounded expansion",
                       "--how-to-apply", "Keep weights", "--keywords", "vault"], self.env)
        self.assertEqual(p.returncode, 0, p.stdout)
        kinds = [e["event"] for e in self.events()]
        self.assertIn("note_created", kinds)

    def test_each_command_appends_rather_than_rewrites(self):
        for _ in range(3):
            run_vg(["search", "graph"], self.env)
        self.assertEqual(len(self.events()), 3)

    def test_written_even_with_telemetry_disabled(self):
        # VG_MONITOR_ENABLED=0 is set in env: the log must not depend on the app.
        run_vg(["context", "graph"], self.env)
        self.assertEqual(len(self.events()), 1)

    def test_logging_can_be_disabled(self):
        run_vg(["context", "graph"], {**self.env, "VG_LOG_ENABLED": "0"})
        self.assertFalse(self.logs.exists() and any(self.logs.iterdir()))


class TestNeverBreaksTheCommand(LogTestBase):
    def test_unwritable_log_dir_leaves_exit_code_and_stdout_unchanged(self):
        baseline, _ = run_vg(["context", "graph traversal"], {**self.env, "VG_LOG_ENABLED": "0"})
        self.logs.mkdir()
        os.chmod(self.logs, stat.S_IRUSR | stat.S_IXUSR)   # read-only directory
        p, _ = run_vg(["context", "graph traversal"], self.env)
        self.assertEqual(p.returncode, 0)
        strip = lambda o: re.sub(r'"queryId":"[^"]*",?', "", o)   # each run gets its own transaction id
        self.assertEqual(strip(p.stdout), strip(baseline.stdout), "stdout identical with a failing log")
        self.assertEqual(p.stderr.strip(), "", "no stderr noise either")

    def test_log_dir_that_is_a_file(self):
        self.logs.write_text("not a directory")
        p, _ = run_vg(["context", "graph"], self.env)
        self.assertEqual(p.returncode, 0)
        json.loads(p.stdout)


class TestRetention(LogTestBase):
    def seed(self, days_ago: int) -> Path:
        self.logs.mkdir(exist_ok=True)
        f = self.logs / f"vault-{(date.today() - timedelta(days=days_ago)).isoformat()}.jsonl"
        f.write_text('{"event":"query"}\n')
        return f

    def test_deletes_old_keeps_recent_and_unrelated(self):
        old8, old10 = self.seed(8), self.seed(10)
        keep7, keep6, keep1 = self.seed(7), self.seed(6), self.seed(1)
        unrelated = self.logs / "notes.txt"
        unrelated.write_text("keep me")
        near_miss = self.logs / "vault-2020-01-01.jsonl.bak"
        near_miss.write_text("keep me too")

        run_vg(["context", "graph"], self.env)

        self.assertFalse(old8.exists(), "8 days old is past the 7-day retention")
        self.assertFalse(old10.exists())
        for f in (keep7, keep6, keep1):
            self.assertTrue(f.exists(), f"{f.name} is within retention")
        self.assertTrue(unrelated.exists(), "never touches files outside the exact pattern")
        self.assertTrue(near_miss.exists(), "a near-miss filename is not the pattern")
        self.assertTrue(self.today_file().exists())

    def test_retention_is_by_filename_date_not_mtime(self):
        recent_name_old_mtime = self.seed(2)
        long_ago = 60 * 60 * 24 * 90
        os.utime(recent_name_old_mtime, (os.path.getatime(recent_name_old_mtime) - long_ago,
                                         os.path.getmtime(recent_name_old_mtime) - long_ago))
        run_vg(["context", "graph"], self.env)
        self.assertTrue(recent_name_old_mtime.exists())


if __name__ == "__main__":
    unittest.main()
