"""Project scope (#40): a carried keyword that is also a project id warns (R-VAULT-006.C10); `--project`
follows the inventory's `predecessor` and `related` projects, `--project-strict` does not (R-VAULT-022.C9,
F-VAULT-7.AC4); `doctor` reports ids notes carry that the inventory does not define (R-VAULT-022.C10); a
handoff answer under `--project` lists only the daily logs that mention the project (R-VAULT-010.C8)."""

from __future__ import annotations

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

| id | name | aliases | description | predecessor | related |
|---|---|---|---|---|---|
| specitout | SpecItOut | sio-plugins | Spec-driven development plugins | sio-legacy | vibeitout |
| vibeitout | VibeItOut | | Prototype workflow | | |
| sio-legacy | SpecItOut One | | The first plugins | | |
| hackcad | HackCAD | hack-cad | CAD toy | | |
"""

NO_ENV = {"VG_EMBEDDER": "off"}


class FollowedProjectTests(VaultFixture):
    FILES = {
        "Projects/projects.md": INVENTORY,
        "0-Inbox/sio.md": note("Gearbox telemetry in SpecItOut", "Gearbox telemetry.", keywords=["vault"],
                               extra_fm="\nprojects: [specitout]"),
        "0-Inbox/vio.md": note("Gearbox telemetry in VibeItOut", "Gearbox telemetry.", keywords=["vault"],
                               extra_fm="\nprojects: [vibeitout]"),
        "0-Inbox/legacy.md": note("Gearbox telemetry of old", "Gearbox telemetry.", keywords=["vault"],
                                  extra_fm="\nprojects: [sio-legacy]"),
        "0-Inbox/cad.md": note("Gearbox telemetry in HackCAD", "Gearbox telemetry.", keywords=["vault"],
                               extra_fm="\nprojects: [hackcad]"),
        "0-Inbox/stray.md": note("Stray", "Body.", extra_fm="\nprojects: [nowhere]"),
        "0-Inbox/stray2.md": note("Stray two", "Body.", extra_fm="\nprojects: [nowhere]"),
    }

    def test_project_follows_predecessor_and_related(self):
        data, _ = self.vg("search", "gearbox telemetry", "--project", "specitout")
        self.assertEqual(sorted(r["path"] for r in data["results"]),
                         ["0-Inbox/legacy.md", "0-Inbox/sio.md", "0-Inbox/vio.md"])
        self.assertEqual(data["scope"]["projects"], ["specitout"])
        self.assertEqual(data["scope"]["projects_followed"], ["sio-legacy", "vibeitout"])
        ctx, _ = self.vg("context", "gearbox telemetry", "--project", "sio-plugins", "--retrieval", "text",
                         env=NO_ENV)
        self.assertIn("0-Inbox/vio.md", [m["path"] for m in ctx["matches"]])
        self.assertEqual(ctx["scope"]["projects_followed"], ["sio-legacy", "vibeitout"])
        brief, _ = self.vg("context", "gearbox telemetry", "--project", "specitout", "--retrieval", "text",
                           "--brief", env=NO_ENV)
        self.assertEqual(brief["scope"]["projects_followed"], ["sio-legacy", "vibeitout"])

    def test_project_strict_scopes_to_the_named_project_alone(self):
        data, _ = self.vg("search", "gearbox telemetry", "--project", "specitout", "--project-strict")
        self.assertEqual([r["path"] for r in data["results"]], ["0-Inbox/sio.md"])
        self.assertNotIn("projects_followed", data["scope"])
        self.assertTrue(data["scope"]["strict"])
        ctx, _ = self.vg("context", "gearbox telemetry", "--project", "specitout", "--project-strict",
                         "--retrieval", "text", env=NO_ENV)
        self.assertEqual([m["path"] for m in ctx["matches"]], ["0-Inbox/sio.md"])

    def test_a_project_without_followed_projects_has_none(self):
        data, _ = self.vg("search", "gearbox telemetry", "--project", "vibeitout")
        self.assertEqual([r["path"] for r in data["results"]], ["0-Inbox/vio.md"])
        self.assertNotIn("projects_followed", data["scope"])

    def test_listing_shows_predecessor_and_related(self):
        data, _ = self.vg("projects")
        row = next(p for p in data["projects"] if p["id"] == "specitout")
        self.assertEqual(row["predecessor"], ["sio-legacy"])
        self.assertEqual(row["related"], ["vibeitout"])
        self.assertEqual(row["description"], "Spec-driven development plugins")

    def test_doctor_reports_unregistered_projects(self):
        data, _ = self.vg("doctor")
        self.assertEqual(data["unregistered_projects"],
                         [{"id": "nowhere", "notes": 2, "sample": ["0-Inbox/stray.md", "0-Inbox/stray2.md"]}])


class KeywordProjectWarningTests(VaultFixture):
    FILES = {
        "Projects/projects.md": INVENTORY,
        "0-Inbox/cad.md": note("Sketch solver", "Sketch solver constraints.", keywords=["hackcad"],
                               extra_fm="\nprojects: [hackcad]"),
        "0-Inbox/other.md": note("Sketch other", "Sketch solver too.", keywords=["vault"]),
    }

    def test_a_carried_keyword_that_is_a_project_id_warns(self):
        data, _ = self.vg("search", "sketch solver", "--keyword", "hackcad")
        self.assertEqual([r["path"] for r in data["results"]], ["0-Inbox/cad.md"])
        self.assertIn("--project hackcad", data["warning"])
        ctx, _ = self.vg("context", "sketch solver", "--keyword", "hackcad", "--retrieval", "text", env=NO_ENV)
        self.assertIn("--project hackcad", ctx["warning"])
        brief, _ = self.vg("context", "sketch solver", "--keyword", "hackcad", "--retrieval", "text", "--brief",
                           env=NO_ENV)
        self.assertIn("--project hackcad", brief["warning"])

    def test_an_ordinary_keyword_does_not_warn(self):
        data, _ = self.vg("search", "sketch solver", "--keyword", "vault")
        self.assertNotIn("warning", data)


class ProjectHandoffTests(VaultFixture):
    FILES = {
        "Projects/projects.md": INVENTORY,
        "DailyNotes/2026-12-01.md": note("2026-12-01", "- HackCAD: sketch solver; next: renderer", type_="daily"),
        "DailyNotes/2026-12-02.md": note("2026-12-02", "- MockItDown: renderer icons done", type_="daily"),
        "DailyNotes/2026-12-03.md": note("2026-12-03", "- hack-cad renderer: shading fixed", type_="daily"),
        "0-Inbox/cad.md": note("Renderer plan", "Renderer plan for the toy.", extra_fm="\nprojects: [hackcad]"),
    }

    def test_project_handoff_lists_only_logs_that_mention_the_project(self):
        out, _ = self.vg("search", "renderer handoff", "--project", "hackcad")
        daily = sorted(r["path"] for r in out["results"] if r["path"].startswith("DailyNotes/"))
        self.assertEqual(daily, ["DailyNotes/2026-12-01.md", "DailyNotes/2026-12-03.md"])
        ctx, _ = self.vg("context", "where did we leave off on the renderer", "--project", "hackcad", env=NO_ENV)
        self.assertEqual(ctx["retrieval"]["mode"], "recency")
        self.assertNotIn("DailyNotes/2026-12-02.md", [m["path"] for m in ctx["matches"]])

    def test_unscoped_handoff_keeps_every_matching_log(self):
        out, _ = self.vg("search", "renderer handoff")
        self.assertIn("DailyNotes/2026-12-02.md", [r["path"] for r in out["results"]])


if __name__ == "__main__":
    unittest.main()
