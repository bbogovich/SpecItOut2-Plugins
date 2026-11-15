"""Which search pass answered a query, in the log and in `vg curation` (SpecItOut#52).

`vg search` runs an all-terms pass and falls back to any-term when it finds nothing. The
fallback's answer looks like a hit, so the log records `matchMode` and curation reports the
fallbacks beside the zero-result queries as vault gaps.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vaultfixture import VaultFixture, note  # noqa: E402


class MatchModeTests(VaultFixture):
    FILES = {
        "Areas/telemetry.md": note("Telemetry publisher", "The telemetry publisher never blocks.",
                                   keywords=["vault"]),
        "Areas/graph.md": note("Graph traversal", "Weighted graph traversal decays relevance.",
                               keywords=["vault"]),
    }

    def test_search_logs_which_pass_answered(self):
        self.vg("search", "telemetry publisher", env=self.log_env)
        self.vg("search", "telemetry zebra", env=self.log_env)
        modes = [e["matchMode"] for e in self.log_events("query")]
        self.assertEqual(modes, ["all", "any"])

    def test_context_reports_and_logs_the_match_mode(self):
        data, _ = self.vg("context", "telemetry zebra", env=self.log_env)
        self.assertEqual(data["match_mode"], "any term")
        self.assertEqual(self.log_events("query")[0]["matchMode"], "any")

    def test_no_match_logs_no_match_mode(self):
        self.vg("search", "zebra", env=self.log_env)
        self.assertNotIn("matchMode", self.log_events("query")[0])

    def test_curation_reports_any_term_fallbacks_as_gaps(self):
        self.vg("context", "telemetry zebra", env=self.log_env)
        self.vg("context", "telemetry zebra", env=self.log_env)
        self.vg("context", "telemetry publisher", env=self.log_env)
        report, _ = self.vg("curation", env=self.log_env)
        self.assertEqual(report["any_term_queries"], 2)
        self.assertEqual(len(report["any_term"]), 1)
        self.assertEqual(report["any_term"][0]["times"], 2)
        self.assertIn("telemetry zebra", report["any_term"][0]["query"])


if __name__ == "__main__":
    unittest.main()
