"""The vault-client changes from the accepted 2026-11-16 and 2026-11-25 analysis proposals.

- VP-13: `--project` accepts any inventory project (and its aliases), with an empty answer and a hint when it
  has no notes yet, instead of "unknown project".
- VP-14: tags that are vocabulary keywords (KEYWORDS.md) scope as keywords; capture writes them when no
  --keywords are given; doctor lists notes without keywords.
- VP-16: feedback refuses a question that only asks whether the results helped, or restates the query.
- VP-17: a capture outside every registered project is tagged with the working folder's name.
- VP-19 / VP-24: curation lists same-name notes in different folders; similar_unlinked leaves daily logs out.
- VP-20: `feedback --absent`, and a none-useful query followed by a matching capture in the same session,
  count as correct absences, not misses.
- VP-21: `search` carries a `retrieval` block (mode, weak_match) for the query log.
- VP-22: handoff questions return the newest daily logs and notes about the subject first.
- VP-25: feedback stats label groups by mode and command ("text (search)").
"""
from __future__ import annotations

import os
import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vaultfixture import VaultFixture, note  # noqa: E402

from specitout.vault.querylog import check_question  # noqa: E402

INVENTORY = """---
title: Project inventory
type: index
---

| id | name | aliases | description |
|---|---|---|---|
| specitout | SpecItOut | sio-plugins | Plugins |
| mockitdown | MockItDown | | Mock-ups (no notes yet) |
"""

KEYWORDS = """# Keywords

| keyword | n | scope |
|---|---|---|
| swift | 1 | Swift |
| swiftui | 1 | SwiftUI |
| web | 0 | Web |
"""


class ScopeTests(VaultFixture):
    FILES = {
        "Projects/projects.md": INVENTORY,
        "KEYWORDS.md": KEYWORDS,
        "0-Inbox/swift-build.md": note("swift build of a SwiftUI app fails under Command Line Tools",
                                       "Macros need Xcode.", tags=["swiftui", "troubleshooting"],
                                       keywords=["swift"]),
        "0-Inbox/no-keywords.md": note("Loose note", "Nothing scoped.", tags=["misc"]),
        "Memory/specitout/plugins.md": note("SpecItOut plugins live in one repository", "One repo.",
                                            type_="memory", keywords=["swift"]),
    }

    def test_inventory_project_without_notes_is_an_empty_answer(self):
        out, _ = self.vg("search", "anything", "--project", "mockitdown")
        self.assertNotIn("error", out)
        self.assertEqual(out["count"], 0)
        self.assertIn("has no notes yet", out["hint"])
        bad, _ = self.vg("search", "anything", "--project", "nosuchproject", expect_ok=False)
        self.assertIn("unknown project", bad["error"])

    def test_alias_scopes_as_its_project(self):
        out, _ = self.vg("search", "plugins repository", "--project", "sio-plugins")
        self.assertEqual([r["path"] for r in out["results"]], ["Memory/specitout/plugins.md"])

    def test_vocabulary_tag_scopes_as_a_keyword(self):
        out, _ = self.vg("search", "swift build Command Line Tools", "--keyword", "swiftui")
        self.assertIn("0-Inbox/swift-build.md", [r["path"] for r in out["results"]])

    def test_doctor_lists_notes_without_keywords(self):
        out, _ = self.vg("doctor")
        self.assertIn("0-Inbox/no-keywords.md", out["without_keywords"]["sample"])
        self.assertNotIn("0-Inbox/swift-build.md", out["without_keywords"]["sample"])

    def test_capture_derives_keywords_from_vocabulary_tags(self):
        out, _ = self.vg("capture", "SwiftUI previews need a host app", "--type", "toolchain", "--body", "x",
                         "--tags", "swiftui,misc", "--project", "none")
        self.assertIn("keywordsDerived", out)
        self.assertIn("keywords: [swiftui]", self.read(out["path"]))

    def test_search_reports_a_retrieval_block(self):
        out, _ = self.vg("search", "zebra quokka", env={"VG_EMBEDDER": "off"})
        self.assertEqual(out["retrieval"]["mode"], "full-text")


class OriginTests(VaultFixture):
    FILES = {"Projects/projects.md": INVENTORY}

    def test_capture_outside_projects_is_tagged_with_the_folder(self):
        work = os.path.join(os.path.expanduser("~"), ".vault-test-origin", "QwenEvaluation")
        os.makedirs(os.path.join(work, ".git"), exist_ok=True)
        self.addCleanup(lambda: __import__("shutil").rmtree(os.path.dirname(work), ignore_errors=True))
        out, _ = self.vg("capture", "Invader sprites are 16 by 8", "--type", "derived", "--body", "x", "--keywords", "sprites",
                         env={"CLAUDE_PROJECT_DIR": work})
        self.assertIn("qwenevaluation", self.read(out["path"]))
        self.assertIn("origin", out)
        found, _ = self.vg("search", "QwenEvaluation")
        self.assertEqual([r["path"] for r in found["results"]], [out["path"]])
        none, _ = self.vg("capture", "Unrelated general fact", "--type", "derived", "--body", "y", "--keywords", "facts",
                          "--project", "none", env={"CLAUDE_PROJECT_DIR": work})
        self.assertNotIn("origin", none)


class HandoffTests(VaultFixture):
    FILES = {
        "DailyNotes/2026-10-01.md": note("2026-10-01", "- mockitdown: first pack drafted", type_="daily"),
        "DailyNotes/2026-11-20.md": note("2026-11-20", "- mockitdown: retro pack done; next: icons",
                                         type_="daily"),
        "Projects/Other/handoff.md": note("Other project handoff and re-entry", "Unrelated handoff re-entry note."),
    }

    def test_handoff_question_returns_the_newest_daily_log_first(self):
        out, _ = self.vg("search", "mockitdown handoff re-entry")
        paths = [r["path"] for r in out["results"]]
        self.assertEqual(paths[0], "DailyNotes/2026-11-20.md")
        self.assertNotIn("Projects/Other/handoff.md", paths)
        self.assertEqual(out["recency"]["subject"], "mockitdown")
        ctx, _ = self.vg("context", "where did the last mockitdown session leave off", env={"VG_EMBEDDER": "off"})
        self.assertEqual(ctx["retrieval"]["mode"], "recency")
        self.assertEqual(ctx["matches"][0]["path"], "DailyNotes/2026-11-20.md")


class CurationTests(VaultFixture):
    FILES = {
        "0-Inbox/openviking-compared.md": note("OpenViking compared", "Copy one."),
        "Projects/BusyMind/openviking-compared.md": note("OpenViking compared", "Copy two."),
        "Areas/index.md": note("Index A", "x"),
        "Resources/index.md": note("Index B", "y"),
    }

    def test_same_name_notes_are_listed(self):
        out, _ = self.vg("curation", env={"VG_EMBEDDER": "off"})
        names = {g["name"]: g["paths"] for g in out["same_name_notes"]["groups"]}
        self.assertEqual(names, {"openviking-compared.md": ["0-Inbox/openviking-compared.md",
                                                            "Projects/BusyMind/openviking-compared.md"]})
        self.assertIn("log", out["source"])


class FeedbackTests(VaultFixture):
    FILES = {"Areas/zensical.md": note("Zensical navigation tabs", "Absolute URLs render as tabs.",
                                       keywords=["web"])}

    def env(self):
        return {**self.log_env, "VG_LOG_DB": os.path.join(self.tmp, "log.sqlite"), "VG_EMBEDDER": "off",
                "CLAUDE_CODE_SESSION_ID": "sess-1"}

    def test_question_checks(self):
        self.assertIsNotNone(check_question("Did the vault help with finding info about invader sprites?", "invader"))
        self.assertIsNotNone(check_question("zensical navigation tabs", "zensical navigation tabs"))
        self.assertIsNone(check_question("Is the station-tumble pilot-injury bug already captured?",
                                         "pilot injury station tumble"))

    def test_absent_and_capture_after_count_as_correct_absence(self):
        env = self.env()
        q1, _ = self.vg("search", "podman rootless dns", env=env)
        out, _ = self.vg("feedback", q1["queryId"], "--question", "Is the rootless DNS failure recorded?",
                         "--absent", env=env)
        self.assertTrue(out["absent"])
        q2, _ = self.vg("search", "quokka migration", env=env)
        self.vg("capture", "Quokka migration needs a flag", "--type", "derived", "--body", "x", "--keywords", "quokka",
                "--project", "none", env=env)
        self.vg("feedback", q2["queryId"], "--question", "How are quokkas migrated?", "--none", env=env)
        q3, _ = self.vg("search", "zensical tabs", env=env)
        self.vg("feedback", q3["queryId"], "--question", "How does Zensical render nav tabs?", "--none", env=env)
        refused, _ = self.vg("feedback", q3["queryId"], "--question", "Did the results help?", "--none",
                             env=env, expect_ok=False)
        self.assertIn("error", refused)
        stats, _ = self.vg("feedback", "stats", env=env)
        (g,) = stats["groups"]
        self.assertEqual(g["grp"], "text (search)")
        self.assertEqual((g["queries"], g["correct_absence"], g["misses"]), (3, 2, 1))
        self.assertEqual(g["answered"], 0.0)
        con = sqlite3.connect(os.path.join(self.tmp, "log.sqlite"))
        self.assertEqual(con.execute("SELECT COUNT(*) FROM captures").fetchone()[0], 1)
        con.close()


if __name__ == "__main__":
    unittest.main()
