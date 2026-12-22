"""Projects as note metadata (VP-6): `projects:` front matter, the `projects` index table,
`--project` scoping, the project inventory note and the reviewed backfill."""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vaultfixture import VaultFixture, note  # noqa: E402

INVENTORY = """---
title: Project inventory
type: index
keywords: [vault]
---

# Project inventory

| id | name | aliases | description |
|---|---|---|---|
| specitout | SpecItOut | sio-plugins | Spec-driven development plugins |
| arenavm | ArenaVM | | Game VM |
"""


class ProjectTests(VaultFixture):
    FILES = {
        "Projects/projects.md": INVENTORY,
        "0-Inbox/listed.md": note("Telemetry listed", "Telemetry for both.",
                                  keywords=["vault"], extra_fm="\nprojects: [specitout, arenavm]"),
        "0-Inbox/legacy.md": note("Telemetry legacy", "Telemetry legacy field.", project="SpecItOut",
                                  keywords=["vault"]),
        "Memory/arenavm/decision.md": note("Telemetry folder", "Telemetry by folder.", keywords=["vault"]),
        "Areas/general.md": note("Telemetry general", "Telemetry general knowledge.", keywords=["vault"],
                                 tags=["arenavm"]),
        "0-Inbox/aliased.md": note("Aliased", "Body.", project="sio-plugins"),
    }

    def projects_of(self, rel):
        db = self.db()
        return json.loads(db.get("SELECT projects FROM nodes WHERE path = ?", rel)["projects"])

    def test_index_reads_list_legacy_field_and_folder(self):
        self.assertEqual(self.projects_of("0-Inbox/listed.md"), ["specitout", "arenavm"])
        self.assertEqual(self.projects_of("0-Inbox/legacy.md"), ["specitout"])
        self.assertEqual(self.projects_of("Memory/arenavm/decision.md"), ["arenavm"])
        # R-VAULT-022.C11 (#41): a tag that is an inventory id is a project when nothing else names one.
        self.assertEqual(self.projects_of("Areas/general.md"), ["arenavm"])
        rows = self.db().all("SELECT project FROM projects WHERE path = '0-Inbox/listed.md' ORDER BY project")
        self.assertEqual([r["project"] for r in rows], ["arenavm", "specitout"])

    def test_search_project_scope_is_any_of_and_case_insensitive(self):
        data, _ = self.vg("search", "telemetry", "--project", "ArenaVM")
        self.assertEqual(sorted(r["path"] for r in data["results"]),
                         ["0-Inbox/listed.md", "Areas/general.md", "Memory/arenavm/decision.md"])
        data, _ = self.vg("search", "telemetry", "--project", "arenavm,specitout")
        self.assertEqual(len(data["results"]), 4)
        self.assertIn("projects", data["results"][0])

    def test_context_project_scope_limits_seeds(self):
        data, _ = self.vg("context", "telemetry", "--project", "specitout", "--retrieval", "text")
        self.assertEqual(sorted(m["path"] for m in data["matches"]), ["0-Inbox/legacy.md", "0-Inbox/listed.md"])

    def test_unknown_project_is_an_error(self):
        data, _ = self.vg("search", "telemetry", "--project", "nosuch", expect_ok=False)
        self.assertEqual(data["error"], "unknown project 'nosuch'")

    def test_project_id_used_as_keyword_suggests_project(self):
        data, _ = self.vg("search", "telemetry", "--keyword", "arenavm", expect_ok=False)
        self.assertIn("--project arenavm", data["hint"])

    def test_capture_writes_projects_list(self):
        data, _ = self.vg("capture", "Telemetry new", "--body", "Distinct body text about widgets.",
                          "--keywords", "vault", "--project", "SpecItOut,arenavm", "--type", "derived")
        text = self.read(data["path"])
        self.assertIn("projects: [specitout, arenavm]", text)
        self.assertNotIn("\nproject:", text)
        self.assertNotIn("projectWarning", data)
        data, _ = self.vg("capture", "Other new", "--body", "Something else entirely about gears.",
                          "--keywords", "vault", "--project", "unlisted")
        self.assertIn("projectWarning", data)

    def test_capture_infers_the_project_from_the_working_directory(self):
        repo = os.path.join(self.tmp, "work", "SpecItOut-Specification")
        os.makedirs(os.path.join(repo, ".specitout"))
        sub = os.path.join(repo, "docs")
        os.makedirs(sub)
        data, _ = self.vg("capture", "Inferred note", "--body", "Something about sprockets and cogs.",
                          "--keywords", "vault", env={"CLAUDE_PROJECT_DIR": sub})
        self.assertIn("projects: [specitout]", self.read(data["path"]))
        self.assertIn("projectInferred", data)
        data, _ = self.vg("capture", "Not project work", "--body", "Unrelated musings on teapots.",
                          "--keywords", "vault", "--project", "none", env={"CLAUDE_PROJECT_DIR": sub})
        self.assertNotIn("projects:", self.read(data["path"]))

    def test_capture_in_an_unlisted_repo_warns(self):
        repo = os.path.join(self.tmp, "work", "Unlisted")
        os.makedirs(os.path.join(repo, ".git"))
        data, _ = self.vg("trouble", "Widget crash", "--root-cause", "a race", "--fix", "a lock",
                          "--prevention", "tests", "--keywords", "vault", env={"CLAUDE_PROJECT_DIR": repo})
        self.assertIn("matches no project", data["projectWarning"])

    def test_doctor_lists_inbox_notes_without_project(self):
        data, _ = self.vg("doctor")
        self.assertEqual(data["inbox_without_project"]["count"], 0)
        self.write("0-Inbox/loose.md", note("Loose", "No project."))
        self.index()
        data, _ = self.vg("doctor")
        self.assertEqual(data["inbox_without_project"]["sample"], ["0-Inbox/loose.md"])

    def test_listing_counts_and_unregistered(self):
        data, _ = self.vg("projects")
        counts = {p["id"]: p["notes"] for p in data["projects"]}
        self.assertEqual(counts, {"specitout": 2, "arenavm": 3})
        self.assertEqual(data["unregistered"], [{"id": "sio-plugins", "notes": 1}])

    def test_backfill_plan_then_apply(self):
        plan, _ = self.vg("projects", "backfill")
        by_path = {n["path"]: n for n in plan["notes"]}
        self.assertEqual(by_path["0-Inbox/legacy.md"]["proposed"], ["specitout"])
        self.assertEqual(by_path["0-Inbox/aliased.md"]["proposed"], ["specitout"])     # alias resolved
        self.assertEqual(by_path["Areas/general.md"]["reasons"], {"arenavm": ["tag/keyword"]})
        self.assertNotIn("0-Inbox/listed.md", by_path)                                 # already right
        self.assertNotIn("Projects/projects.md", by_path)
        path = os.path.join(self.tmp, "plan.json")
        out, _ = self.vg("projects", "backfill", "--out", path)
        self.assertEqual(out["written"], path)
        with open(path) as fh:
            reviewed = json.load(fh)
        reviewed["notes"] = [n for n in reviewed["notes"] if n["path"] != "Areas/general.md"]  # reviewer drops one
        with open(path, "w") as fh:
            json.dump(reviewed, fh)
        result, _ = self.vg("projects", "backfill", "--apply", path)
        self.assertEqual(result["skipped"], [])
        legacy = self.read("0-Inbox/legacy.md")
        self.assertIn("projects: [specitout]", legacy)
        self.assertNotIn("\nproject:", legacy)
        self.assertNotIn("projects:", self.read("Areas/general.md"))
        self.assertEqual(self.projects_of("0-Inbox/aliased.md"), ["specitout"])

    def test_migration_fills_projects_for_an_older_index(self):
        db_path = os.path.join(self.tmp, "graph.sqlite")
        conn = sqlite3.connect(db_path)
        conn.execute("DROP TABLE projects")
        conn.execute("ALTER TABLE nodes DROP COLUMN projects")
        conn.execute("UPDATE meta SET value = '3' WHERE key = 'schema_version'")
        conn.commit()
        conn.close()
        from specitout.vault.db import open_db
        open_db(db_path, readonly=True).close()   # a reader of an older index upgrades it first
        self.assertEqual(self.projects_of("0-Inbox/legacy.md"), ["specitout"])
        self.assertEqual(self.projects_of("Memory/arenavm/decision.md"), ["arenavm"])


if __name__ == "__main__":
    unittest.main()
