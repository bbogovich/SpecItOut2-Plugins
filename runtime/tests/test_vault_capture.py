"""Capture: what writing to the vault must guarantee.

Capture is the only write path, and a session captures mid-task without watching the
result. So the rules have to hold in code: a note is linked, its relation comes from the
closed vocabulary, `relates-to` cannot be inflated past the cap, a read-only area is
never written, and a half-written note never reaches the graph.

Run: cd python && python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specitout.vault.capture import (CaptureError, capture_memory, capture_note,  # noqa: E402
                                     capture_troubleshooting, link_notes)
from specitout.vault.db import open_db  # noqa: E402
from vaultfixture import VaultFixture, note  # noqa: E402


class CaptureTest(VaultFixture):
    FILES = {
        "Topic/alpha.md": note("Alpha widget", "The alpha widget.", keywords=["hardware"]),
        "Topic/beta.md": note("Beta gadget", "The beta gadget.", keywords=["hardware"]),
        "SAP/internal.md": note("Employer note", "Not ours to write."),
    }
    CONFIG = {"readOnlyPrefixes": ["SAP/"]}

    def edges_from(self, path):
        db = open_db(self.cfg["db"])
        try:
            return db.all("SELECT * FROM edges WHERE src_path = ?", path)
        finally:
            db.close()

    def body_of(self, rel):
        return self.read(rel)

    # ── a captured note exists, is indexed, and is reachable ─────────────────

    def test_a_captured_note_is_written_indexed_and_linked(self):
        out = capture_note(self.cfg, {"title": "Widget calibration trick", "type": "toolchain",
                                      "body": "Turn it twice.", "confidence": "verified",
                                      "keywords": ["hardware"],
                                      "links": [{"target": "Topic/alpha.md", "rel": "relates-to",
                                                 "weight": 0.4}]})
        path = out["path"]
        self.assertTrue(os.path.exists(os.path.join(self.vault, path)), out)
        db = open_db(self.cfg["db"])
        try:
            self.assertIsNotNone(db.get("SELECT 1 FROM nodes WHERE path = ?", path),
                                 "a captured note must be in the graph immediately")
        finally:
            db.close()
        self.assertEqual([e["dst_path"] for e in self.edges_from(path)], ["Topic/alpha.md"])

    def test_a_strong_link_writes_the_reciprocal_backlink(self):
        out = capture_note(self.cfg, {"title": "Depends on alpha", "type": "reference",
                                      "body": "x", "keywords": ["hardware"],
                                      "links": [{"target": "Topic/alpha.md", "rel": "depends-on",
                                                 "weight": 0.9}]})
        self.assertIn(out["path"].rsplit("/", 1)[-1][:-3], self.body_of("Topic/alpha.md"),
                      "a link at weight >= 0.5 must appear in the target as a backlink")

    def test_memory_and_trouble_notes_carry_their_structure(self):
        memory = capture_memory(self.cfg, {"decision": "Use one index", "why": "Two drift",
                                           "howToApply": "Write once", "keywords": ["hardware"],
                                           "links": [{"target": "Topic/alpha.md", "rel": "constrains",
                                                      "weight": 0.9}]})
        text = self.read(memory["path"])
        self.assertIn("Two drift", text)
        self.assertIn("Write once", text)

        trouble = capture_troubleshooting(self.cfg, {"symptom": "Widget jams", "rootCause": "Grit",
                                                     "fix": "Clean it", "prevention": "Cover it",
                                                     "keywords": ["hardware"],
                                                     "links": [{"target": "Topic/beta.md",
                                                                "rel": "caused-by", "weight": 0.8}]})
        text = self.read(trouble["path"])
        for expected in ("Grit", "Clean it", "Cover it"):
            self.assertIn(expected, text)

    # ── the rules that must not be bypassable ────────────────────────────────

    def test_relates_to_above_the_cap_is_refused(self):
        with self.assertRaises(CaptureError):
            capture_note(self.cfg, {"title": "Too strong", "type": "reference", "body": "x",
                                    "keywords": ["hardware"],
                                    "links": [{"target": "Topic/alpha.md", "rel": "relates-to",
                                               "weight": 0.9}]})

    def test_relates_to_at_the_cap_is_allowed(self):
        out = capture_note(self.cfg, {"title": "At the cap", "type": "reference", "body": "x",
                                      "keywords": ["hardware"],
                                      "links": [{"target": "Topic/alpha.md", "rel": "relates-to",
                                                 "weight": 0.5}]})
        self.assertTrue(out.get("path"))

    def test_a_read_only_area_is_never_written(self):
        before = self.read("SAP/internal.md")
        with self.assertRaises(CaptureError):
            link_notes(self.cfg, "SAP/internal.md",
                       [{"target": "Topic/alpha.md", "rel": "relates-to", "weight": 0.4}])
        self.assertEqual(self.read("SAP/internal.md"), before,
                         "an employer-owned area must be byte-identical after a refused write")

    def test_capture_without_keywords_is_refused(self):
        # R-VAULT-016.C7 (#41): a note with no keywords is invisible to scoped queries, so it is not written.
        with self.assertRaises(CaptureError) as err:
            capture_note(self.cfg, {"title": "No keywords here", "type": "reference", "body": "x",
                                    "links": [{"target": "Topic/alpha.md", "rel": "relates-to", "weight": 0.3}]})
        self.assertIn("No keywords", str(err.exception))
        self.assertFalse(os.path.exists(os.path.join(self.vault, "0-Inbox", "no-keywords-here.md")))

    # ── linking an existing note ─────────────────────────────────────────────

    def test_link_notes_adds_a_typed_link_to_an_existing_note(self):
        link_notes(self.cfg, "Topic/alpha.md",
                   [{"target": "Topic/beta.md", "rel": "depends-on", "weight": 0.8}])
        self.index()
        edges = [(e["dst_path"], e["rel"]) for e in self.edges_from("Topic/alpha.md")]
        self.assertIn(("Topic/beta.md", "depends-on"), edges)

    def test_an_unknown_relation_cannot_smuggle_in_a_strong_link(self):
        # An invented relation degrades to `relates-to`, which is capped at 0.5 — so a
        # strong link under a made-up name is refused rather than silently downgraded.
        with self.assertRaises(CaptureError):
            link_notes(self.cfg, "Topic/alpha.md",
                       [{"target": "Topic/beta.md", "rel": "invented-relation", "weight": 0.9}])

    def test_an_unknown_relation_at_a_weak_weight_degrades_to_relates_to(self):
        link_notes(self.cfg, "Topic/alpha.md",
                   [{"target": "Topic/beta.md", "rel": "invented-relation", "weight": 0.3}])
        self.index()
        for edge in self.edges_from("Topic/alpha.md"):
            if edge["dst_path"] == "Topic/beta.md":
                self.assertEqual(edge["rel"], "relates-to", "the vocabulary is closed")


class UnknownWriteFlagTest(VaultFixture):
    """SpecItOut#53: a write command given a flag it does not define is refused before
    anything is written, and the help names --keywords for the write commands."""

    FILES = {"Topic/alpha.md": note("Alpha widget", "The alpha widget.", keywords=["hardware"])}

    def inbox_files(self):
        inbox = os.path.join(self.vault, "0-Inbox")
        return sorted(os.listdir(inbox)) if os.path.isdir(inbox) else []

    def test_capture_with_keyword_is_refused_and_writes_nothing(self):
        data, proc = self.vg("capture", "Repro two", "--keyword", "hardware", "--body", "x",
                             expect_ok=False)
        self.assertEqual(proc.returncode, 2, proc.stdout)
        self.assertIn("--keyword", data["error"])
        self.assertIn("--keywords", data["error"], "names the flag that was meant")
        self.assertEqual(self.inbox_files(), [])

    def test_memory_and_trouble_and_log_refuse_unknown_flags(self):
        for args in (["memory", "D", "--why", "w", "--how-to-aply", "x"],
                     ["trouble", "S", "--root-cause", "c", "--keyword", "hardware"],
                     ["log", "Did a thing", "--tag", "x"],
                     ["link", "Topic/alpha.md", "--links", "Topic/alpha.md:relates-to:0.3"]):
            data, proc = self.vg(*args, expect_ok=False)
            self.assertEqual(proc.returncode, 2, f"{args}: {proc.stdout}")
            self.assertIn("unknown flag", data["error"])

    def test_known_flags_still_work(self):
        data, _ = self.vg("capture", "Known flags", "--keywords", "hardware", "--body", "x",
                          "--type", "reference", "--link", "Topic/alpha.md:relates-to:0.3",
                          "--pretty")
        self.assertNotIn("warning", data)

    def test_help_documents_keywords_for_write_commands(self):
        _, proc = self.vg("help")
        write = proc.stdout.split("WRITE", 1)[1].split("MAINTENANCE", 1)[0]
        self.assertIn("--keywords", write)


if __name__ == "__main__":
    unittest.main()
