"""What the daily log records to judge retrieval, and which events curation reads (SpecItOut#44).

Search and context log the total matches before truncation and how many were returned; every
event carries the queue run and Claude Code session it came from; `vg curation` leaves
`vg serve` replays out unless asked.
"""

from __future__ import annotations

import json
import os
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vaultfixture import VaultFixture, note  # noqa: E402


class TotalsAndRunTests(VaultFixture):
    # More matching notes than the search's candidate window (40), so the total has to be
    # counted beyond it.
    FILES = {f"Areas/widget-{i:02d}.md": note(f"Widget {i}", "A widget note.", keywords=["hw"])
             for i in range(45)}

    def test_search_logs_total_and_returned(self):
        data, _ = self.vg("search", "widget", "--limit", "3", env=self.log_env)
        self.assertEqual(data["count"], 3)
        event = self.log_events("query")[0]
        self.assertEqual(event["matchesReturned"], 3)
        self.assertEqual(event["matchesTotal"], 45)

    def test_context_logs_total_seed_matches(self):
        self.vg("context", "widget", env=self.log_env)
        event = self.log_events("query")[0]
        self.assertEqual(event["matchesReturned"], 3)
        self.assertEqual(event["matchesTotal"], 45)

    def test_output_is_unchanged_by_the_count(self):
        data, _ = self.vg("search", "widget", "--limit", "3")
        self.assertNotIn("matchesTotal", data)
        self.assertNotIn("_log", data)

    def test_every_event_carries_the_run_and_session_when_set(self):
        env = {**self.log_env, "SPECITOUT_RUN": "run-7", "CLAUDE_CODE_SESSION_ID": "sess-9"}
        self.vg("search", "widget", env=env)
        self.vg("capture", "Run marker", "--body", "x", "--keywords", "hw", env=env)
        events = self.log_events()
        self.assertEqual(sorted(e["event"] for e in events), ["note_created", "query"])
        for event in events:
            self.assertEqual(event["runId"], "run-7", event["event"])
            self.assertEqual(event["sessionId"], "sess-9", event["event"])

    def test_run_and_session_are_absent_rather_than_empty(self):
        env = {**self.log_env, "SPECITOUT_RUN": "", "CLAUDE_CODE_SESSION_ID": ""}
        self.vg("search", "widget", env=env)
        event = self.log_events("query")[0]
        self.assertNotIn("runId", event)
        self.assertNotIn("sessionId", event)


class CurationServeTests(VaultFixture):
    FILES = {"Areas/a.md": note("Alpha", "alpha", keywords=["k"])}

    def write_log(self, events):
        directory = os.path.join(self.tmp, "logs")
        os.makedirs(directory, exist_ok=True)
        with open(os.path.join(directory, f"vault-{date.today().isoformat()}.jsonl"), "w") as fh:
            for e in events:
                fh.write(json.dumps(e) + "\n")

    def test_serve_replays_are_excluded_by_default(self):
        self.write_log([
            {"event": "query", "command": "search", "arguments": {"term": "x"}, "queryString": "agent",
             "results": []},
            {"event": "query", "command": "search", "arguments": {"q": "x", "via": "serve"},
             "queryString": "GET /search?q=x (vg serve)", "results": []},
        ])
        report, _ = self.vg("curation", env=self.log_env)
        self.assertEqual(report["queries"], 1)
        self.assertEqual(report["serve_excluded"], 1)
        # VP-12: the asker's words (arguments.term), not the queryString description.
        self.assertEqual([z["query"] for z in report["zero_result"]], ["x"])

        report, _ = self.vg("curation", "--include-serve", env=self.log_env)
        self.assertEqual(report["queries"], 2)
        self.assertNotIn("serve_excluded", report)


if __name__ == "__main__":
    unittest.main()
