"""The vault-client improvements from the 2026-11-18 assessment.

- A note named in `--supersedes` is marked `status: superseded`, so retrieval stops returning it; the
  `superseded` command backfills notes superseded before that, finding types only by default.
- `read` after a query in the same session is recorded as implicit feedback, tied to that query; the
  session id comes from CLAUDE_CODE_SESSION_ID, which Claude Code actually exports.
- `context --brief` drops the edge list and repeated fields; the query log still gets the full result.
- Entity-link seeds (opt-in): notes whose short title the query names join the fusion.
- The hybrid method label names the full-text ranking in use.
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vaultfixture import VaultFixture, note  # noqa: E402

from specitout.vault.brief import brief_context  # noqa: E402
from specitout.vault.query import _entity_list  # noqa: E402
from specitout.vault.staleness import set_status_text  # noqa: E402


class SupersedeTests(VaultFixture):
    FILES = {
        "Memory/old-dns.md": note("Podman DNS fails in rootless mode", "Use slirp4netns.",
                                  type_="memory", keywords=["containers"], status="active"),
        "Memory/older-ports.md": note("Rootless ports below 1024 need sysctl", "Set the sysctl.",
                                      type_="memory", keywords=["containers"], status="active"),
        "Memory/newer-ports.md": note("Rootless ports below 1024: use the sysctl or a high port", "Either works.",
                                      type_="memory", keywords=["containers"],
                                      links=[("older-ports", "supersedes", 0.9)]),
        "Areas/swift-combine.md": note("swift-combine", "Combine publishers.", keywords=["swift"]),
        "Areas/swift-observation.md": note("swift-observation", "The Observation framework.", keywords=["swift"],
                                           links=[("swift-combine", "supersedes", 0.9)]),
        "SAP/old.md": note("SAP old", "Mirrored.", type_="memory", keywords=["containers"]),
        "SAP/new.md": note("SAP new", "Mirrored.", type_="memory", keywords=["containers"],
                           links=[("old", "supersedes", 0.9)]),
    }
    CONFIG = {"readOnlyPrefixes": ["SAP/"]}

    def test_supersedes_marks_the_old_note_and_hides_it(self):
        out, _ = self.vg("memory", "Podman DNS in rootless mode works with netavark", "--why", "slirp4netns is gone",
                         "--keywords", "containers", "--supersedes", "old-dns", "--link", "old-dns:supersedes:0.9",
                         "--project", "none")
        self.assertEqual(out["superseded"], ["Memory/old-dns.md"])
        self.assertIn("status: superseded", self.read("Memory/old-dns.md"))
        found, _ = self.vg("search", "Podman DNS rootless")
        paths = [r["path"] for r in found["results"]]
        self.assertNotIn("Memory/old-dns.md", paths)
        self.assertIn(out["path"], paths)
        stale, _ = self.vg("search", "Podman DNS rootless", "--include-stale")
        self.assertIn("Memory/old-dns.md", [r["path"] for r in stale["results"]])

    def test_supersedes_an_unknown_note_is_reported_not_written(self):
        out, _ = self.vg("memory", "Something new about ports", "--keywords", "containers",
                         "--supersedes", "no-such-note", "--project", "none")
        self.assertEqual(out["superseded"], [])
        self.assertEqual(out["supersedeSkipped"][0]["reason"], "not a note in the vault")

    def test_backfill_marks_findings_only_and_never_read_only_areas(self):
        dry, _ = self.vg("superseded")
        self.assertFalse(dry["apply"])
        self.assertEqual([n["path"] for n in dry["notes"]], ["Memory/older-ports.md"])
        left = {n["path"]: n["reason"] for n in dry["left"]}
        self.assertIn("technology succession", left["Areas/swift-combine.md"])
        self.assertEqual(left["SAP/old.md"], "read-only area")
        self.assertIn("status: active", self.read("Memory/older-ports.md"))      # dry run wrote nothing
        done, _ = self.vg("superseded", "--apply")
        self.assertEqual(done["changed"], ["Memory/older-ports.md"])
        self.assertIn("status: superseded", self.read("Memory/older-ports.md"))
        self.assertNotIn("status: superseded", self.read("Areas/swift-combine.md"))
        again, _ = self.vg("superseded")
        self.assertEqual(again["to_mark"], 0)
        everything, _ = self.vg("superseded", "--types", "all")
        self.assertEqual([n["path"] for n in everything["notes"]], ["Areas/swift-combine.md"])

    def test_status_line_rewrite_changes_nothing_else(self):
        text = "---\ntitle: T\nstatus: active\ntags: [a]\nlinks:\n  - target: x\n    rel: uses\n---\n\n# T\n\nbody\n"
        out = set_status_text(text, "superseded")
        self.assertIn("status: superseded", out)
        self.assertIn("tags: [a]\nupdated: ", out)
        self.assertIn("\nlinks:\n  - target: x\n    rel: uses\n---", out)
        self.assertTrue(out.endswith("# T\n\nbody\n"))
        no_status = set_status_text("---\ntitle: T\nlinks:\n  - target: x\n---\nb\n", "superseded")
        self.assertIn("status: superseded\n", no_status.split("links:")[0])


class ImplicitFeedbackTests(VaultFixture):
    FILES = {
        "Areas/telemetry.md": note("Telemetry publisher", "## Delivery\nThe telemetry publisher never blocks.",
                                   keywords=["vault"]),
        "Areas/graph.md": note("Graph traversal", "Weighted graph traversal decays relevance.",
                               keywords=["vault"]),
    }

    def env(self, session="sess-1"):
        return {"VG_LOG_ENABLED": "1", "VG_LOG_DB": os.path.join(self.tmp, "log.sqlite"),
                "SPECITOUT_ACTOR": "agent:fixture", "CLAUDE_CODE_SESSION_ID": session}

    def reads(self):
        con = sqlite3.connect(os.path.join(self.tmp, "log.sqlite"))
        con.row_factory = sqlite3.Row
        try:
            return [dict(r) for r in con.execute("SELECT * FROM reads ORDER BY id")]
        finally:
            con.close()

    def test_session_is_recorded_from_claude_code_session_id(self):
        out, _ = self.vg("search", "telemetry publisher", env=self.env())
        con = sqlite3.connect(os.path.join(self.tmp, "log.sqlite"))
        try:
            (sess,) = con.execute("SELECT session FROM queries WHERE id = ?", (out["queryId"],)).fetchone()
        finally:
            con.close()
        self.assertEqual(sess, "sess-1")

    def test_read_after_query_is_tied_to_that_query(self):
        q, _ = self.vg("context", "telemetry publisher", env=self.env())
        self.vg("read", "Areas/telemetry.md", "--section", "Delivery", env=self.env())
        r = self.reads()
        self.assertEqual(len(r), 1)
        self.assertEqual((r[0]["query_id"], r[0]["rank"], r[0]["role"], r[0]["how"], r[0]["section"]),
                         (q["queryId"], 1, "match", "session", "Delivery"))
        stats, _ = self.vg("feedback", "stats", env=self.env())
        g = stats["implicit"]["groups"][0]
        self.assertEqual((g["queries"], g["read_any"], g["top1_read"]), (1, 1, 1))
        recent, _ = self.vg("feedback", "recent", env=self.env())
        self.assertEqual(recent["queries"][0]["reads"][0]["path"], "Areas/telemetry.md")

    def test_read_in_another_session_is_not_attributed(self):
        self.vg("context", "telemetry publisher", env=self.env("sess-1"))
        self.vg("read", "Areas/telemetry.md", env=self.env("sess-2"))
        self.assertIsNone(self.reads()[0]["query_id"])

    def test_explicit_query_id_attributes_without_a_session(self):
        q, _ = self.vg("search", "telemetry publisher", env=self.env())
        e = {**self.env(), "CLAUDE_CODE_SESSION_ID": ""}
        self.vg("read", "Areas/telemetry.md", "--query-id", q["queryId"], env=e)
        self.assertEqual((self.reads()[0]["query_id"], self.reads()[0]["how"]), (q["queryId"], "explicit"))


class BriefContextTests(VaultFixture):
    FILES = {
        "Areas/telemetry.md": note("Telemetry publisher", "The telemetry publisher never blocks.",
                                   keywords=["vault"], links=[("graph", "uses", 0.8)]),
        "Areas/graph.md": note("Graph traversal", "Weighted graph traversal decays relevance.",
                               keywords=["vault"]),
    }

    def test_brief_keeps_matches_and_links_but_not_edges(self):
        full, _ = self.vg("context", "telemetry publisher")
        brief, _ = self.vg("context", "telemetry publisher", "--brief")
        self.assertNotIn("graph", brief)
        self.assertEqual([m["path"] for m in brief["matches"]], [m["path"] for m in full["matches"]])
        self.assertIn("Areas/graph.md", [n["path"] for n in brief["linked"]])
        self.assertIn("uses from telemetry", brief["linked"][0]["via"])
        self.assertLess(len(json.dumps(brief)), len(json.dumps(full)))
        self.assertTrue(brief["queryId"])

    def test_brief_and_entity_links_are_switches_anywhere_on_the_line(self):
        out, _ = self.vg("context", "--brief", "--entity-links", "telemetry publisher")
        self.assertEqual(out["query"], "telemetry publisher")
        self.assertIn("linked", out)

    def test_brief_drops_a_summary_that_restates_the_title(self):
        out = brief_context({"queryId": "q", "query": "x", "matches": [
            {"path": "M.md", "title": "Use netavark", "summary": "Decision: Use netavark", "section": "Use netavark"}],
            "graph": {"nodes": []}})
        self.assertNotIn("summary", out["matches"][0])
        self.assertNotIn("section", out["matches"][0])

    def test_config_can_make_brief_the_default(self):
        with open(self.config_path) as fh:
            cfg = json.load(fh)
        cfg["contextFormat"] = "brief"
        with open(self.config_path, "w") as fh:
            json.dump(cfg, fh)
        out, _ = self.vg("context", "telemetry publisher")
        self.assertIn("linked", out)


class EntityLinkTests(VaultFixture):
    FILES = {
        "Areas/electron-ipc-security.md": note("electron-ipc-security", "Context isolation.", keywords=["web"]),
        "Areas/electron-notes.md": note("electron-notes", "General Electron notes.", keywords=["web"]),
        "Areas/swiftui.md": note("swiftui", "SwiftUI overview.", keywords=["swift"]),
        "Memory/long.md": note("A long memory note title that names electron ipc security in passing", "x",
                               type_="memory", keywords=["web"]),
    }

    def test_only_specific_short_titles_link(self):
        db = self.db()
        self.assertEqual(_entity_list(db, "electron ipc security", None), ["Areas/electron-ipc-security.md"])
        self.assertEqual(_entity_list(db, "swiftui canvas", None), [])          # one word: an overview note
        self.assertEqual(_entity_list(db, "electron ipc security", {"Areas/electron-notes.md"}), [])


class HybridLabelTests(unittest.TestCase):
    def test_label_names_the_ranking(self):
        from specitout.vault import query_search as Q      # the module that builds the label (A-VAULT-3)
        src = Path(Q.__file__).read_text()
        self.assertNotIn('"hybrid: full-text coverage + chunk vectors', src)
        self.assertIn('f"hybrid: full-text {fts_ranking(opts)} + chunk vectors', src)


if __name__ == "__main__":
    unittest.main()
