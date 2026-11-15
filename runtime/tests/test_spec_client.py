"""Spec client — change-history-driven retrieval (process/clients.md#how-changes-works).

Runs against the REAL specification (read-only) and against synthetic specs for the
edge cases the real one does not yet exercise, such as 1.10.0 vs 1.9.0.

Run: cd python && python3 -m unittest tests.test_spec_client -v
"""

from __future__ import annotations

import re
import shutil
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from specitout.issues.model import IssueError  # noqa: E402
from specitout.spec import client as spec  # noqa: E402

REAL_SPEC = Path(__file__).resolve().parents[3] / "SpecItOut-Specification" / "docs"


def page(title: str, version: str, body: str, revisions: list[tuple]) -> str:
    rows = "\n".join(f"| {v} | 2026-01-01 | {c} |" for v, c in revisions)
    return (f"---\ntitle: {title}\nspec_version: {version}\nstatus: approved\nupdated: 2026-01-01\n---\n\n"
            f"{textwrap.dedent(body).strip()}\n\n## Revision history\n\n| Version | Date | Change |\n|---|---|---|\n{rows}\n")


@unittest.skipUnless((REAL_SPEC / "meta" / "change-history.md").exists(), "real specification not present")
class TestAgainstRealSpec(unittest.TestCase):
    def test_changes_1_0_0_to_1_1_0_returns_exactly_the_1_1_0_row(self):
        text = (REAL_SPEC / "meta" / "change-history.md").read_text()
        row = next(line for line in text.splitlines() if line.startswith("| 1.1.0 |"))
        expected = set(re.findall(r"`([^`]+)`", row.split("|")[3]))
        self.assertEqual(len(expected), 12)
        out = spec.changes(REAL_SPEC, "1.0.0", "1.1.0")
        self.assertEqual({p["path"] for p in out["pages"]}, expected)
        self.assertEqual(out["count"], 12)

    def test_changes_returns_revision_rows_not_bodies(self):
        out = spec.changes(REAL_SPEC, "1.0.0", "1.1.0")
        for p in out["pages"]:
            self.assertNotIn("content", p)
            self.assertTrue(p["revisions"], f"{p['path']} should carry its 1.1.0 row")
            self.assertTrue(all(r["version"] == "1.1.0" for r in p["revisions"]))

    def test_requirement_and_section_extraction(self):
        r = spec.requirement(REAL_SPEC, "R-ISSUE-008")
        self.assertEqual(r["path"], "app/issues.md")
        self.assertTrue(r["content"].startswith("### R-ISSUE-008"))
        self.assertIn("**Verification.**", r["content"])
        self.assertNotIn("R-ISSUE-007", r["content"], "the block must stop at the next requirement")
        s = spec.page(REAL_SPEC, "app/issues.md", section="R-ISSUE-008")
        self.assertEqual(s["content"], r["content"])

    def test_a_fenced_example_is_not_a_requirement(self):
        with self.assertRaisesRegex(IssueError, "not defined"):
            spec.requirement(REAL_SPEC, "R-EXAMPLE-001")


class TestSynthetic(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sio-spec-"))
        d = self.tmp / "docs"
        (d / "meta").mkdir(parents=True)
        (d / "app").mkdir()
        (self.tmp / "VERSION").write_text("1.10.0\n")
        (d / "meta" / "change-history.md").write_text(page("Change history", "1.10.0", """
            # Change history

            | Version | Date | Pages | Summary |
            |---|---|---|---|
            | 1.10.0 | 2026-03-01 | `app/b.md` | ten |
            | 1.9.0 | 2026-02-01 | `app/a.md`, `app/b.md` | nine |
            | 1.2.0 | 2026-01-15 | `app/a.md` | two |
            """, [("1.10.0", "x")]))
        (d / "app" / "a.md").write_text(page("A", "1.9.0", """
            # A

            ### R-A-001 — First

            **Requirement.** Do a thing.

            ```markdown
            ### R-A-999 — inside a fence, not real
            ```

            ### R-A-002 — Second

            **Requirement.** Do another.
            """, [("1.9.0", "a nine"), ("1.2.0", "a two")]))
        (d / "app" / "b.md").write_text(page("B", "1.10.0", "# B\n\nsearchable phrase here",
                                             [("1.10.0", "b ten"), ("1.9.0", "b nine")]))
        self.spec = d

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_versions_compare_numerically_not_lexically(self):
        out = spec.changes(self.spec, "1.9.0", "1.10.0")
        self.assertEqual([v["version"] for v in out["versions"]], ["1.10.0"])
        self.assertEqual([p["path"] for p in out["pages"]], ["app/b.md"])
        self.assertEqual([r["version"] for r in out["pages"][0]["revisions"]], ["1.10.0"])

    def test_range_is_exclusive_of_from_inclusive_of_to(self):
        out = spec.changes(self.spec, "1.2.0", "1.9.0")
        self.assertEqual([v["version"] for v in out["versions"]], ["1.9.0"])
        self.assertEqual({p["path"] for p in out["pages"]}, {"app/a.md", "app/b.md"})

    def test_union_of_pages_across_versions(self):
        out = spec.changes(self.spec, "1.0.0", "1.10.0")
        self.assertEqual(out["count"], 2)
        a = next(p for p in out["pages"] if p["path"] == "app/a.md")
        self.assertEqual([r["version"] for r in a["revisions"]], ["1.9.0", "1.2.0"])

    def test_empty_range_and_bad_input(self):
        self.assertEqual(spec.changes(self.spec, "1.10.0", "1.10.0")["count"], 0)
        with self.assertRaisesRegex(IssueError, "newer than"):
            spec.changes(self.spec, "1.10.0", "1.9.0")
        with self.assertRaisesRegex(IssueError, "major.minor.patch"):
            spec.changes(self.spec, "1.9", "1.10.0")

    def test_requirement_block_boundaries_and_fences(self):
        block = spec.requirement(self.spec, "R-A-001")["content"]
        self.assertIn("Do a thing.", block)
        self.assertNotIn("R-A-002", block)
        with self.assertRaises(IssueError):
            spec.requirement(self.spec, "R-A-999")

    def test_page_cannot_escape_the_spec_directory(self):
        with self.assertRaisesRegex(IssueError, "no such page"):
            spec.page(self.spec, "../VERSION")

    def test_search_returns_matches_not_bodies(self):
        out = spec.search(self.spec, "searchable phrase")
        self.assertEqual(out["count"], 1)
        self.assertEqual(out["results"][0]["path"], "app/b.md")
        self.assertNotIn("content", out["results"][0])

    def test_version(self):
        self.assertEqual(spec.version(self.spec)["version"], "1.10.0")


if __name__ == "__main__":
    unittest.main()
