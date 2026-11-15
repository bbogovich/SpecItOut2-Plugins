"""Reference specifications through the spec client (R-WS-007, process/clients.md).

`sio spec requirement <Name>:<R-ID>`, `page <Name>:<page>` and `search <term> --ref <Name>`
resolve `<Name>` through the project's `references`. An unknown alias is an error naming the
alias; a reference missing at its path is an error naming the path.

Run: python3 -m unittest discover -s python/tests -t python/tests
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from specitout import sio  # noqa: E402
from specitout.issues.model import IssueError  # noqa: E402
from specitout.spec import client as spec  # noqa: E402


def write_spec(root: Path, version: str, rid: str, title: str) -> None:
    docs = root / "docs"
    (docs / "meta").mkdir(parents=True)
    (docs / "app").mkdir()
    (root / "VERSION").write_text(version + "\n")
    (docs / "meta" / "change-history.md").write_text(
        "---\ntitle: Change history\n---\n\n| Version | Date | Pages | Summary |\n|---|---|---|---|\n"
        f"| {version} | 2026-01-01 | `app/thing.md` | first |\n")
    (docs / "app" / "thing.md").write_text(
        f"---\ntitle: {title}\nstatus: approved\nspec_version: {version}\n---\n\n# {title}\n\n"
        f"### {rid} — The thing exists\n\n**Requirement.** It MUST exist, said {title}.\n\n---\n\n"
        "## Revision history\n")


class TestReferences(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sio-refs-"))
        self.consumer = self.tmp / "Product" / "Product-Specification"
        write_spec(self.consumer, "2.0.0", "R-PROD-001", "Product")
        write_spec(self.tmp / "CallSheet" / "CallSheet-Specification", "0.1.0", "R-CS-001", "CallSheet")
        (self.consumer / ".specitout").mkdir()
        (self.consumer / ".specitout" / "sdd.json").write_text(json.dumps({
            "kind": "specification", "project": "Product", "spec": "docs",
            "references": [
                {"name": "CallSheet", "spec": "../../CallSheet/CallSheet-Specification/docs", "version": "0.1.0"},
                {"name": "ShotList", "spec": "../../ShotList/ShotList-Specification/docs", "version": "0.2.0"},
            ]}))
        subprocess.run(["git", "init", "-q", str(self.consumer)], check=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def sio(self, *argv: str) -> tuple[int, dict]:
        try:
            return sio.run(list(argv) + ["--project", str(self.consumer)])
        except IssueError as err:
            return 1, {"error": str(err)}

    def test_requirement_by_prefix_reads_the_reference(self):
        code, out = self.sio("spec", "requirement", "CallSheet:R-CS-001")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["id"], "R-CS-001")
        self.assertIn("said CallSheet", out["content"])
        self.assertEqual(out["reference"]["name"], "CallSheet")
        self.assertEqual(out["reference"]["version"], "0.1.0")

    def test_requirement_by_ref_flag(self):
        code, out = self.sio("spec", "requirement", "R-CS-001", "--ref", "CallSheet")
        self.assertEqual(code, 0, out)
        self.assertIn("said CallSheet", out["content"])

    def test_without_a_ref_the_primary_specification_is_read(self):
        code, out = self.sio("spec", "requirement", "R-PROD-001")
        self.assertEqual(code, 0, out)
        self.assertNotIn("reference", out)

    def test_a_spec_ref_is_read_as_written(self):
        code, out = self.sio("spec", "page", "CallSheet:app/thing.md#r-cs-001")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["section"], "R-CS-001")
        self.assertTrue(out["content"].startswith("### R-CS-001"))

    def test_search_with_ref(self):
        code, out = self.sio("spec", "search", "said CallSheet", "--ref", "CallSheet")
        self.assertEqual(code, 0, out)
        self.assertEqual(out["count"], 1)

    def test_unknown_alias_names_the_alias(self):
        code, out = self.sio("spec", "requirement", "Lighting:R-CS-001")
        self.assertNotEqual(code, 0)
        self.assertIn("'Lighting'", out["error"])

    def test_missing_reference_names_the_path(self):
        code, out = self.sio("spec", "search", "x", "--ref", "ShotList")
        self.assertNotEqual(code, 0)
        self.assertIn(str((self.tmp / "ShotList" / "ShotList-Specification" / "docs").resolve()), out["error"])

    def test_contradicting_ref_and_prefix_is_refused(self):
        code, out = self.sio("spec", "requirement", "CallSheet:R-CS-001", "--ref", "ShotList")
        self.assertEqual(code, 2)
        self.assertIn("contradicts", out["error"])

    def test_references_lists_presence(self):
        code, out = self.sio("spec", "references")
        self.assertEqual(code, 0, out)
        present = {r["name"]: r["present"] for r in out["references"]}
        self.assertEqual(present, {"CallSheet": True, "ShotList": False})
        self.assertNotIn("legacy_dependencies", out)

    def test_legacy_dependencies_key_is_reported_not_read(self):
        sdd = self.consumer / ".specitout" / "sdd.json"
        doc = json.loads(sdd.read_text())
        doc["dependencies"] = doc.pop("references")
        sdd.write_text(json.dumps(doc))
        code, out = self.sio("spec", "references")
        self.assertEqual(out["count"], 0)
        self.assertIn("references", out["legacy_dependencies"])
        code, out = self.sio("spec", "requirement", "CallSheet:R-CS-001")
        self.assertNotEqual(code, 0)
        self.assertIn("dependencies", out["error"])

    def test_split_alias(self):
        self.assertEqual(spec.split_alias("CallSheet:app/a.md#r-cs-001"), ("CallSheet", "app/a.md#r-cs-001"))
        self.assertEqual(spec.split_alias("R-WS-007"), (None, "R-WS-007"))
        self.assertEqual(spec.split_alias("app/workspaces.md#r-ws-007"), (None, "app/workspaces.md#r-ws-007"))


if __name__ == "__main__":
    unittest.main()
