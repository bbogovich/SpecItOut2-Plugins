"""#34: compare actors left out of curation, the project scope in feedback reports, and the labelled
baseline set with its replay harness (R-VAULT-025.C8, R-VAULT-023.C9, R-VAULT-030.C7–C8)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vaultfixture import VaultFixture, note  # noqa: E402

EVAL = Path(__file__).resolve().parent.parent / "eval"


class CompareActorCurationTests(VaultFixture):
    """R-VAULT-025 TC-4 (C8)."""
    FILES = {"Areas/a.md": note("Alpha", "alpha", keywords=["k"])}

    def write_log(self, events):
        directory = os.path.join(self.tmp, "logs")
        os.makedirs(directory, exist_ok=True)
        with open(os.path.join(directory, f"vault-{date.today().isoformat()}.jsonl"), "w") as fh:
            for e in events:
                fh.write(json.dumps(e) + "\n")

    def test_compare_and_bench_actors_are_left_out_unless_asked_for(self):
        self.write_log([
            {"event": "query", "command": "search", "arguments": {"term": "x"}, "results": [],
             "actor": "agent:claude"},
            {"event": "query", "command": "search", "arguments": {"term": "y"}, "results": [],
             "actor": "agent:compare"},
            {"event": "query", "command": "search", "arguments": {"term": "z"}, "results": [],
             "actor": "bench:pg"},
        ])
        report, _ = self.vg("curation", env=self.log_env)
        self.assertEqual(report["queries"], 1)
        self.assertEqual(report["compare_excluded"], 2)
        report, _ = self.vg("curation", "--include-compare", env=self.log_env)
        self.assertEqual(report["queries"], 3)
        self.assertNotIn("compare_excluded", report)


class ProjectScopeTests(VaultFixture):
    """R-VAULT-023 TC-4 (C9)."""
    FILES = {"Areas/qt.md": note("Qt Fusion style", "Qt Fusion style widgets draw checked buttons lighter.",
                                 keywords=["qt"], project="hackcad"),
             "Areas/other.md": note("Fusion reactor", "Fusion widgets elsewhere.", keywords=["qt"])}

    def env(self):
        return {**self.log_env, "VG_LOG_DB": os.path.join(self.tmp, "log.sqlite"), "SPECITOUT_ACTOR": "agent:claude"}

    def test_recent_shows_and_stats_groups_by_project(self):
        self.vg("search", "Fusion", "--project", "hackcad", env=self.env())
        self.vg("search", "Fusion", env=self.env())
        recent, _ = self.vg("feedback", "recent", env=self.env())
        projects = sorted(json.dumps(q["project"]) for q in recent["queries"])
        self.assertEqual(projects, ['["hackcad"]', "[]"])
        # stats counts queries with feedback: report one for each
        for q in recent["queries"]:
            self.vg("feedback", q["id"], "--question", "How are checked buttons drawn in the Qt theme?",
                    "--useful", q["results"][0]["path"], env=self.env())
        stats, _ = self.vg("feedback", "stats", "--by", "project", env=self.env())
        groups = {g["grp"]: g["queries"] for g in stats["groups"]}
        self.assertEqual(groups, {"hackcad": 1, "": 1})


class BaselineAndReplayTests(VaultFixture):
    """R-VAULT-030 TC-3 (C7, C8)."""
    FILES = {
        "Areas/telemetry.md": note("Telemetry publisher", "The telemetry publisher never blocks the command.",
                                   keywords=["vault"]),
        "Areas/graph.md": note("Graph traversal", "Weighted graph traversal decays relevance per hop.",
                               keywords=["vault"]),
    }

    def env(self, actor="agent:claude"):
        return {**self.log_env, "VG_LOG_DB": os.path.join(self.tmp, "log.sqlite"), "SPECITOUT_ACTOR": actor}

    def script(self, name, *args, env=None):
        e = {**os.environ, "VG_LOG_DB": os.path.join(self.tmp, "log.sqlite"), **(env or {})}
        return subprocess.run([sys.executable, str(EVAL / name), *args], capture_output=True, text=True,
                              env=e, timeout=120)

    def query(self, text, actor="agent:claude"):
        out, _ = self.vg("search", text, "--limit", "3", env=self.env(actor))
        return out

    def label(self):
        a = self.query("telemetry publisher")
        self.vg("feedback", a["queryId"], "--question", "Why does logging never delay a vault command?",
                "--useful", "Areas/telemetry.md", env=self.env())
        b = self.query("graph traversal")
        self.vg("feedback", b["queryId"], "--question", "How does relevance fall off with each hop?",
                "--useful", "Areas/graph.md", env=self.env())
        c = self.query("kubernetes operator")
        self.vg("feedback", c["queryId"], "--question", "How do I deploy a cluster controller?", "--absent",
                env=self.env())
        d = self.query("telemetry publisher", actor="agent:compare")
        self.vg("feedback", d["queryId"], "--question", "Why does logging never delay a vault command?",
                "--useful", "Areas/telemetry.md", env=self.env())

    def test_baseline_labels_rows_and_refuses_to_overwrite(self):
        self.label()
        out = os.path.join(self.tmp, "baseline.jsonl")
        p = self.script("make_baseline.py", "--out", out)
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = [json.loads(line) for line in Path(out).read_text().splitlines()]
        self.assertEqual(sorted(r["label"] for r in rows), ["absent", "useful", "useful"])
        useful = next(r for r in rows if r["query"] == "telemetry publisher")
        self.assertEqual((useful["command"], useful["useful"]), ("search", ["Areas/telemetry.md"]))
        self.assertEqual(useful["args"].get("limit"), 3)
        before = Path(out).read_text()
        p = self.script("make_baseline.py", "--out", out)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(Path(out).read_text(), before)

    def test_replay_reports_the_figures_and_is_repeatable(self):
        self.label()
        base = os.path.join(self.tmp, "baseline.jsonl")
        self.assertEqual(self.script("make_baseline.py", "--out", base).returncode, 0)
        target = ["--config", self.config_path, "--vault", self.vault, "--db", os.path.join(self.tmp, "graph.sqlite")]
        r1, r2 = os.path.join(self.tmp, "r1.json"), os.path.join(self.tmp, "r2.json")
        p = self.script("run_eval.py", "replay", base, "--out", r1, *target)
        self.assertEqual(p.returncode, 0, p.stderr)
        rep = json.loads(Path(r1).read_text())
        fig = rep["figures"]
        self.assertEqual((fig["useful_queries"], fig["absent_queries"]), (2, 1))
        self.assertEqual(fig["top1_useful"], 1.0)
        self.assertEqual(fig["recall_at_3"], 1.0)
        for key in ("weak_precision", "weak_recall"):
            self.assertIn(key, fig)
        self.assertEqual(len(rep["rows"]), 3)
        self.assertEqual(rep["actor"], "agent:compare")
        # the replay is not logged: the log still holds only the four labelling queries
        recent, _ = self.vg("feedback", "recent", "--include-tests", env=self.env())
        self.assertEqual(recent["count"], 4)
        p = self.script("run_eval.py", "replay", base, "--out", r2, "--compare", r1, *target)
        self.assertEqual(p.returncode, 0, p.stderr)
        rep2 = json.loads(Path(r2).read_text())
        self.assertEqual(rep2["figures"], fig)
        self.assertTrue(all(c["change"] in (0, None) for c in rep2["compare"]["changes"].values()))


if __name__ == "__main__":
    unittest.main()
