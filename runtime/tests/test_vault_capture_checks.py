"""Capture checks (#39): R-VAULT-007.C16, R-VAULT-025.C9, R-VAULT-002.C14.

C16: `search --hybrid` seeds as a hybrid `context` does and answers in the shape of `search`, so the check
"is this already recorded?" sees notes worded differently (VP-43); without vectors it runs full text and
says so. C9: `curation` lists the queries reported `--absent` that no capture in the same session followed
within 120 minutes (VP-44). C14: the capture policy's check step runs the hybrid search."""

from __future__ import annotations

import os
import sqlite3
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from vaultfixture import VaultFixture, note  # noqa: E402

LEVELS = {"floor": 0.245, "weak": 0.397, "source": {"floor": "test", "weak": "test"}}
REPO = HERE.parent.parent


class HybridSearchTests(VaultFixture):
    FILES = {
        "Areas/orbit.md": note("Orbiting a scene", "Drag to turn the model around its centre.", keywords=("graphics",)),
        "Areas/camera.md": note("Camera body", "A film camera with a leather case.", keywords=("photo",)),
        "Areas/lens.md": note("Lens mount", "Bayonet and screw mounts.", keywords=("photo",)),
    }
    VEC = [("Areas/orbit.md", (0.61, "Turning")), ("Areas/lens.md", (0.30, ""))]

    def hybrid(self, term, vec=None, why="hybrid: stub vectors", **opts):
        from specitout.vault import query, query_context as qc
        with mock.patch.object(qc, "_vector_list", return_value=(vec, why)), \
                mock.patch("specitout.vault.vectors.thresholds", return_value=LEVELS):
            return query.hybrid_search(self.db(), term, {"_cfg": self.cfg, **opts})

    def test_c16_returns_a_note_worded_differently_in_the_shape_of_search(self):
        from specitout.vault.query import search
        plain = search(self.db(), "camera viewport rotate", {"_cfg": self.cfg})
        self.assertNotIn("Areas/orbit.md", [r["path"] for r in plain["results"]])
        out = self.hybrid("camera viewport rotate", self.VEC)
        self.assertEqual(out["results"][0]["path"], "Areas/orbit.md")
        self.assertEqual(out["results"][0]["section"], "Turning")
        self.assertEqual(out["retrieval"]["mode"], "hybrid")
        self.assertEqual(out["retrieval"]["best_similarity"], 0.61)
        self.assertEqual(out["count"], len(out["results"]))
        self.assertLessEqual(set(plain) - {"weak_match"}, set(out))
        for r in out["results"]:
            self.assertLessEqual(set(plain["results"][0]), set(r))
        self.assertNotIn("graph", out)

    def test_c16_seeds_are_those_of_a_hybrid_context(self):
        from specitout.vault import query_context as qc
        with mock.patch.object(qc, "_vector_list", return_value=(self.VEC, "hybrid: stub vectors")), \
                mock.patch("specitout.vault.vectors.thresholds", return_value=LEVELS):
            seeds, _ = qc._hybrid_seeds(self.db(), "camera viewport rotate", {"_cfg": self.cfg}, 5)
        out = self.hybrid("camera viewport rotate", self.VEC, limit=5)
        self.assertEqual([r["path"] for r in out["results"]], [r["path"] for r in seeds["results"]])

    def test_c16_limit_and_weak_match(self):
        out = self.hybrid("camera viewport rotate", self.VEC, limit=1)
        self.assertEqual(out["count"], 1)
        self.assertNotIn("weak_match", out)
        weak = self.hybrid("camera viewport rotate", [("Areas/lens.md", (0.30, ""))])
        self.assertTrue(weak["weak_match"])
        self.assertTrue(weak["retrieval"]["weak_match"])
        self.assertTrue(weak["hint"].startswith("Weak:"))

    def test_c16_a_near_note_clears_the_any_term_weak_flag(self):
        # Full text alone is weak here (one term of three); the closest note by meaning is not.
        out = self.hybrid("camera viewport rotate", self.VEC)
        self.assertNotIn("weak_match", out)
        self.assertNotIn("Weak:", out["hint"])

    def test_c16_no_full_text_match_does_not_say_no_match(self):
        out = self.hybrid("viewport gimbal", self.VEC)
        self.assertEqual(out["results"][0]["path"], "Areas/orbit.md")
        self.assertNotIn("No match", out["hint"])

    def test_c16_without_vectors_runs_full_text_and_says_so(self):
        from specitout.vault.query import search
        out = self.hybrid("camera", None, "full-text only: no vectors here")
        self.assertEqual(out["retrieval"]["mode"], "full-text")
        self.assertIn("full-text only: no vectors here", out["retrieval"]["note"])
        self.assertEqual([r["path"] for r in out["results"]],
                         [r["path"] for r in search(self.db(), "camera", {"_cfg": self.cfg})["results"]])

    def test_c16_cli_switch_takes_no_value_and_keeps_the_scope(self):
        off = {"VG_EMBEDDER": "off", **self.log_env, "VG_LOG_DB": os.path.join(self.tmp, "log.sqlite")}
        out, _ = self.vg("search", "--hybrid", "camera", "--keyword", "photo", "--limit", "5", env=off)
        self.assertEqual(out["query"], "camera")
        self.assertEqual([r["path"] for r in out["results"]], ["Areas/camera.md"])
        self.assertIn("full-text only: vector retrieval unavailable", out["retrieval"]["note"])
        self.assertIs(self.log_events("query")[-1]["arguments"]["hybrid"], True)
        plain, _ = self.vg("search", "camera", env=off)
        self.assertEqual(plain["retrieval"]["mode"], "full-text")
        self.assertNotIn("hybrid", self.log_events("query")[-1]["arguments"])


class AbsentNotCapturedTests(VaultFixture):
    FILES = {"Areas/camera.md": note("Camera body", "A film camera.", keywords=("photo",))}

    def setUp(self):
        super().setUp()
        self.log_db = os.path.join(self.tmp, "log.sqlite")

    def env(self, session="s-one", actor="agent:fixture"):
        return {**self.log_env, "VG_LOG_DB": self.log_db, "SPECITOUT_ACTOR": actor, "CLAUDE_CODE_SESSION_ID": session}

    def absent(self, text, session="s-one", actor="agent:fixture", report="--absent"):
        out, _ = self.vg("search", text, env=self.env(session, actor))
        self.vg("feedback", out["queryId"], "--question", "How is the shutter timed?", report,
                env=self.env(session, actor))
        return out["queryId"]

    def capture(self, title, session="s-one"):
        self.vg("capture", title, "--type", "derived", "--body", "Text of the note.", "--keywords", "photo",
                "--confidence", "assumed", "--project", "none", env=self.env(session))

    def report(self, *flags):
        out, _ = self.vg("curation", *flags, env=self.env())
        return out

    def ids(self, *flags):
        return [q["queryId"] for q in self.report(*flags)["absent_not_captured"]]

    def shift(self, qid, minutes):
        con = sqlite3.connect(self.log_db)
        with con:
            con.execute("UPDATE queries SET ts = strftime('%Y-%m-%dT%H:%M:%S', ts, ?) WHERE id = ?",
                        (f"{minutes} minutes", qid))
        con.close()

    def test_c9_lists_an_absence_without_a_capture_with_id_text_and_session(self):
        qid = self.absent("shutter timing")
        rep = self.report()
        self.assertEqual(rep["absent_not_captured_queries"], 1)
        row = rep["absent_not_captured"][0]
        self.assertEqual((row["queryId"], row["query"], row["session"]), (qid, "shutter timing", "s-one"))

    def test_c9_a_capture_in_the_session_within_the_window_answers_it(self):
        self.absent("shutter timing")
        self.capture("Leaf blades open in stages")
        self.assertEqual(self.ids(), [])

    def test_c9_a_capture_of_another_session_does_not(self):
        qid = self.absent("shutter timing")
        self.capture("Leaf blades open in stages", session="s-two")
        self.assertEqual(self.ids(), [qid])

    def test_c9_a_capture_before_the_query_or_after_the_window_does_not(self):
        late = self.absent("shutter timing")
        self.capture("Leaf blades open in stages")
        self.shift(late, -121)
        early = self.absent("flash sync")
        self.shift(early, 5)
        self.assertEqual(set(self.ids()), {late, early})
        self.shift(late, 2)
        self.assertEqual(self.ids(), [early])

    def test_c9_only_the_latest_report_counts(self):
        qid = self.absent("camera")
        self.vg("feedback", qid, "--question", "How is the shutter timed?", "--none", env=self.env())
        self.assertEqual(self.ids(), [])

    def test_c9_test_and_compare_actors_only_when_asked_for(self):
        t = self.absent("shutter timing", actor="test:suite")
        c = self.absent("flash sync", actor="agent:compare")
        self.assertEqual(self.ids(), [])
        self.assertEqual(self.ids("--include-tests"), [t])
        self.assertEqual(self.ids("--include-compare"), [c])

    def test_c9_limit_cuts_the_list_not_the_count(self):
        self.absent("shutter timing")
        self.absent("flash sync")
        rep = self.report("--limit", "1")
        self.assertEqual((len(rep["absent_not_captured"]), rep["absent_not_captured_queries"]), (1, 2))

    def test_c9_a_missing_query_log_is_not_created(self):
        rep = self.report()
        self.assertEqual(rep["absent_not_captured"], [])
        self.assertFalse(os.path.exists(self.log_db))


class CapturePolicyTests(unittest.TestCase):
    def test_c14_the_check_step_is_a_hybrid_search(self):
        text = (REPO / "SIO-Vault" / "policies" / "vault-capture.md").read_text(encoding="utf-8")
        self.assertIn('sio-vault search "<key phrase>" --hybrid --keyword <scope> --limit 5', text)


if __name__ == "__main__":
    unittest.main()
