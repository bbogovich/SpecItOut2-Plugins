"""Capture metadata (#41): a capture without keywords and a project id given as a keyword are refused; the
project is taken from the link targets before the working directory; tags that are inventory ids are projects.

R-VAULT-016.C7, C8 (TC-7); R-VAULT-022.C11 (TC-4); F-VAULT-5.AC5.
"""

from __future__ import annotations

import json
import os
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
| specitout | SpecItOut | | Spec-driven development plugins |
| hackcad | HackCAD | | CAD tool |
| mockitdown | MockItDown | | Mockup tool |
"""

KEYWORDS = """# Keywords

| keyword | description |
|---|---|
| vault | the knowledge vault |
| geometry | geometric kernels |
"""


class CaptureMetadataTests(VaultFixture):
    FILES = {
        "Projects/projects.md": INVENTORY,
        "KEYWORDS.md": KEYWORDS,
        "0-Inbox/kernel.md": note("Kernel choice", "The kernel is OCCT.", keywords=["geometry"],
                                  extra_fm="\nprojects: [hackcad]"),
        "0-Inbox/sketch.md": note("Sketch solver", "The solver is iterative.", keywords=["geometry"],
                                  extra_fm="\nprojects: [hackcad]"),
        "0-Inbox/plugin.md": note("Plugin note", "Plugins are packaged.", keywords=["vault"],
                                  extra_fm="\nprojects: [specitout]"),
        "0-Inbox/loose.md": note("Loose note", "No project at all.", keywords=["vault"]),
        "0-Inbox/tagged.md": note("Mockup tagged", "Mockups render quickly.", keywords=["vault"],
                                  tags=["mockitdown", "ui"]),
        "Memory/specitout/tag-wins.md": note("Tag over folder", "Filed under one, tagged another.",
                                             keywords=["vault"], tags=["hackcad"]),
        "0-Inbox/listed-wins.md": note("List over tag", "Listed projects stand.", keywords=["vault"],
                                       tags=["hackcad"], extra_fm="\nprojects: [specitout]"),
    }

    def setUp(self):
        super().setUp()
        # A working directory of project specitout, so the cwd fallback is observable.
        self.repo = os.path.join(self.tmp, "work", "SpecItOut-Specification")
        os.makedirs(os.path.join(self.repo, ".specitout"))
        self.env = {"CLAUDE_PROJECT_DIR": self.repo}

    def files(self):
        out = []
        for root, _, names in os.walk(self.vault):
            out += [os.path.relpath(os.path.join(root, n), self.vault) for n in names]
        return sorted(out)

    # ── R-VAULT-016.C7 ───────────────────────────────────────────────────────

    def test_capture_without_keywords_is_refused_and_writes_nothing(self):
        before = self.files()
        data, proc = self.vg("capture", "T", "--body", "B", "--link", "kernel:relates-to:0.4",
                             expect_ok=False, env=self.env)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("No keywords", data["error"])
        self.assertEqual(self.files(), before)
        for cmd in (("memory", "Use a lock"), ("trouble", "Widget crash")):
            data, proc = self.vg(*cmd, expect_ok=False, env=self.env)
            self.assertEqual(proc.returncode, 2, cmd)
            self.assertIn("No keywords", data["error"])
        self.assertEqual(self.files(), before)

    def test_declared_tags_stand_in_for_keywords(self):
        data, _ = self.vg("capture", "Tagged only", "--body", "Distinct text on fillets.", "--tags", "geometry",
                          env=self.env)
        self.assertEqual(data["status"], "created")
        self.assertIn("keywordsDerived", data)
        self.assertIn("keywords: [geometry]", self.read(data["path"]))

    def test_a_project_id_as_keyword_is_refused_naming_project(self):
        before = self.files()
        data, proc = self.vg("capture", "T", "--body", "B", "--keywords", "geometry,hackcad",
                             expect_ok=False, env=self.env)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("--project hackcad", data["error"])
        self.assertEqual(self.files(), before)

    # ── R-VAULT-016.C8 ───────────────────────────────────────────────────────

    def test_project_is_taken_from_the_link_targets(self):
        data, _ = self.vg("capture", "Constraint graph", "--body", "Distinct text on constraint graphs.",
                          "--keywords", "geometry", "--link", "kernel:relates-to:0.4",
                          "--link", "sketch:relates-to:0.4", env=self.env)
        self.assertEqual(data["projectInferred"]["project"], "hackcad")
        self.assertEqual(data["projectInferred"]["source"], "links")
        self.assertIn("projects: [hackcad]", self.read(data["path"]))

    def test_without_a_majority_the_working_directory_project_stands(self):
        data, _ = self.vg("capture", "Mixed links", "--body", "Distinct text on mixed links.",
                          "--keywords", "vault", "--link", "kernel:relates-to:0.4",
                          "--link", "plugin:relates-to:0.4", "--link", "loose:relates-to:0.4", env=self.env)
        self.assertEqual(data["projectInferred"], {**data["projectInferred"], "project": "specitout",
                                                   "source": "cwd"})

    def test_explicit_and_none_projects_override_the_links(self):
        data, _ = self.vg("capture", "Explicit", "--body", "Distinct text on explicit projects.",
                          "--keywords", "vault", "--project", "specitout", "--link", "kernel:relates-to:0.4",
                          env=self.env)
        self.assertNotIn("projectInferred", data)
        self.assertIn("projects: [specitout]", self.read(data["path"]))
        data, _ = self.vg("capture", "No project", "--body", "Distinct text on teapots.",
                          "--keywords", "vault", "--project", "none", "--link", "kernel:relates-to:0.4",
                          env=self.env)
        self.assertNotIn("projectInferred", data)
        self.assertNotIn("projects:", self.read(data["path"]))

    # ── R-VAULT-022.C11 ──────────────────────────────────────────────────────

    def projects_of(self, rel):
        return json.loads(self.db().get("SELECT projects FROM nodes WHERE path = ?", rel)["projects"])

    def test_tags_that_are_inventory_ids_are_projects(self):
        self.assertEqual(self.projects_of("0-Inbox/tagged.md"), ["mockitdown"])
        self.assertEqual(self.projects_of("Memory/specitout/tag-wins.md"), ["hackcad", "specitout"])
        self.assertEqual(self.projects_of("0-Inbox/listed-wins.md"), ["specitout"])
        data, _ = self.vg("search", "mockups", "--project", "mockitdown")
        self.assertEqual([r["path"] for r in data["results"]], ["0-Inbox/tagged.md"])

    def test_an_inventory_change_rederives_projects_on_the_next_index(self):
        self.assertEqual(self.projects_of("0-Inbox/loose.md"), [])
        self.write("0-Inbox/loose.md", note("Loose note", "No project at all.", keywords=["vault"], tags=["newproj"]))
        self.index()
        self.assertEqual(self.projects_of("0-Inbox/loose.md"), [])
        self.write("Projects/projects.md", INVENTORY + "| newproj | NewProj | | New |\n")
        result = self.index()
        self.assertGreater(result["indexed"], 1)  # a full pass
        self.assertEqual(self.projects_of("0-Inbox/loose.md"), ["newproj"])


if __name__ == "__main__":
    unittest.main()
