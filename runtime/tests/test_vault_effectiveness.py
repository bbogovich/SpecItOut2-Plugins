"""The measurements behind the curator's effectiveness analysis (SpecItOut#21, R-VAULT-037).

`vg curation` reports what the analysis needs as numbers, so the report measures rather than
asserts: the approximate applicable share defined in R-MON-007, query volume by command, and
for each link or hub it ranks, the queries that support the finding. It writes nothing.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vaultfixture import VaultFixture, note  # noqa: E402


def q(query_string, results, command="context"):
    return {"event": "query", "command": command, "arguments": {}, "queryString": query_string,
            "results": results}


def hit(path):
    return {"path": path, "depth": 0}


def via(path, src, rel):
    return {"path": path, "depth": 1, "viaPath": src, "viaRel": rel}


class EffectivenessTests(VaultFixture):
    FILES = {
        "Areas/a.md": note("Alpha", "alpha", keywords=["k"]),
        "Areas/b.md": note("Beta", "beta", keywords=["k"]),
        "Areas/c.md": note("Gamma", "gamma", keywords=["k"]),
        "Areas/d.md": note("Delta", "delta", keywords=["k"]),
    }

    def write_log(self, events):
        directory = os.path.join(self.tmp, "logs")
        os.makedirs(directory, exist_ok=True)
        with open(os.path.join(directory, f"vault-{date.today().isoformat()}.jsonl"), "w") as fh:
            for e in events:
                fh.write(json.dumps(e) + "\n")

    def test_applicable_share_follows_r_mon_007(self):
        # R-MON-007's verification: two direct matches, one note over depends-on, one over
        # relates-to -> three likely applicable, one likely unrelated.
        self.write_log([q("one", [hit("Areas/a.md"), hit("Areas/b.md"),
                                  via("Areas/c.md", "Areas/a.md", "depends-on"),
                                  via("Areas/d.md", "Areas/a.md", "relates-to")])])
        report, _ = self.vg("curation", env=self.log_env)
        share = report["approximate_applicable"]
        self.assertEqual(share["likely_applicable"], 3)
        self.assertEqual(share["likely_unrelated"], 1)
        self.assertEqual(share["share"], 0.75)
        self.assertIn("approximate", share["derivation"])

    def test_volume_by_command(self):
        self.write_log([q("one", [hit("Areas/a.md")]), q("two", [], "search"), q("three", [], "search")])
        report, _ = self.vg("curation", env=self.log_env)
        self.assertEqual(report["by_command"], {"search": 2, "context": 1})

    def test_ranked_links_and_hubs_cite_their_queries(self):
        events = [q(f"query {i}", [hit("Areas/a.md"), via("Areas/b.md", "Areas/a.md", "relates-to"),
                                   via("Areas/c.md", "Areas/a.md", "relates-to"),
                                   via("Areas/d.md", "Areas/a.md", "relates-to"),
                                   via("Areas/b.md", "Areas/a.md", "relates-to")]) for i in range(4)]
        events[0]["hubsSkipped"] = ["Areas/hub-index.md"]
        self.write_log(events)
        report, _ = self.vg("curation", env=self.log_env)
        top = report["retype_candidates"][0]
        self.assertEqual(top["example_queries"], ["query 0", "query 1", "query 2"])
        self.assertEqual(report["hub_candidates"][0]["example_queries"], ["query 0", "query 1", "query 2"])
        self.assertEqual(report["hubs_skipped"][0]["example_queries"], ["query 0"])

    def test_analysis_writes_nothing(self):
        self.write_log([q("one", [hit("Areas/a.md")])])

        def snapshot():
            digest = hashlib.sha256()
            for root, _, files in sorted(os.walk(self.vault)):
                for name in sorted(files):
                    with open(os.path.join(root, name), "rb") as fh:
                        digest.update(name.encode() + fh.read())
            with open(self.cfg["db"], "rb") as fh:
                digest.update(fh.read())
            return digest.hexdigest()

        before = snapshot()
        self.vg("curation", "--days", "0", env=self.log_env)
        self.assertEqual(snapshot(), before)


if __name__ == "__main__":
    unittest.main()
