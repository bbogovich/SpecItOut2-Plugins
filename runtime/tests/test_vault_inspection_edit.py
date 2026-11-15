"""`vg tree`, `vg schema`, `vg sql` (R-VAULT-035, R-VAULT-036) and `vg edit` (R-VAULT-034).

These are what the app's Vault access section and database view stand on (R-NOTE-001,
R-NOTE-002, R-NOTE-006, R-MON-010): the app reads and writes only through them, so their
guarantees — exclusions applied, reads only, the write path's rules — are the app's.

Run: cd python && python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vaultfixture import VaultFixture, note  # noqa: E402


class TreeTest(VaultFixture):
    FILES = {
        "Topic/alpha.md": note("Alpha widget", "The alpha widget.", type_="concept"),
        "Topic/beta.md": note("Beta gadget", "The beta gadget."),
        "Private/hidden.md": note("Hidden", "Excluded."),
        "SAP/internal.md": note("Employer note", "Not ours to write."),
        "root.md": note("Root note", "At the top."),
    }
    CONFIG = {"readOnlyPrefixes": ["SAP/"], "exclude": {"folders": ["Private/"]}}

    def test_tree_groups_notes_by_folder_and_omits_excluded_folders(self):
        out, _ = self.vg("tree")
        folders = {f["path"]: [n["path"] for n in f["notes"]] for f in out["folders"]}
        self.assertEqual(folders["Topic"], ["Topic/alpha.md", "Topic/beta.md"])
        self.assertIn("", folders)
        self.assertNotIn("Private", folders)
        self.assertEqual(out["count"], 4)

    def test_tree_marks_read_only_notes(self):
        out, _ = self.vg("tree")
        flags = {n["path"]: n["read_only"] for f in out["folders"] for n in f["notes"]}
        self.assertTrue(flags["SAP/internal.md"])
        self.assertFalse(flags["Topic/alpha.md"])


class SchemaSqlTest(VaultFixture):
    FILES = {
        "Topic/alpha.md": note("Alpha widget", "The alpha widget."),
        "Topic/beta.md": note("Beta gadget", "The beta gadget."),
        "Topic/gamma.md": note("Gamma", "The gamma."),
    }

    def node_count(self):
        out, _ = self.vg("sql", "SELECT COUNT(*) FROM nodes")
        return out["rows"][0][0]

    def test_schema_lists_tables_with_columns_indexes_and_counts(self):
        out, _ = self.vg("schema")
        tables = {t["name"]: t for t in out["tables"]}
        self.assertEqual(tables["nodes"]["rows"], 3)
        self.assertIn("path", [c["name"] for c in tables["nodes"]["columns"]])
        self.assertIn("idx_edges_src", [i["name"] for i in tables["edges"]["indexes"]])

    def test_a_select_returns_columns_and_rows(self):
        out, _ = self.vg("sql", "SELECT path FROM nodes ORDER BY path LIMIT 3")
        self.assertEqual(out["columns"], ["path"])
        self.assertEqual(len(out["rows"]), 3)
        self.assertFalse(out["truncated"])

    def test_rows_beyond_the_limit_are_truncated_and_say_so(self):
        out, _ = self.vg("sql", "SELECT path FROM nodes", "--limit", "2")
        self.assertEqual(out["count"], 2)
        self.assertTrue(out["truncated"])

    def test_writes_schema_changes_attach_and_pragma_assignments_are_refused(self):
        for statement in ("DELETE FROM nodes", "UPDATE nodes SET title = 'x'",
                          "INSERT INTO meta VALUES ('a', 'b')", "DROP TABLE nodes",
                          "ATTACH DATABASE '/tmp/x.db' AS x", "PRAGMA user_version = 3",
                          "SELECT 1; DELETE FROM nodes",
                          "WITH x AS (SELECT 1) DELETE FROM nodes"):
            out, proc = self.vg("sql", statement, expect_ok=False)
            self.assertEqual(proc.returncode, 2, statement)
            self.assertIn("error", out, statement)
        self.assertEqual(self.node_count(), 3)

    def test_a_keyword_inside_a_string_is_not_a_write(self):
        out, _ = self.vg("sql", "SELECT path FROM nodes WHERE title = 'DELETE me'")
        self.assertEqual(out["rows"], [])


class IndexMisconfiguredTest(VaultFixture):
    FILES = {"Topic/alpha.md": note("Alpha widget", "The alpha widget.")}

    def test_a_missing_vault_directory_is_an_error_not_an_emptied_index(self):
        proc, _ = __import__("_vgutil").run_vg(
            ["--config", self.config_path, "--vault", os.path.join(self.tmp, "no-such-vault"),
             "--db", os.path.join(self.tmp, "graph.sqlite"), "index", "--full"])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("Vault not found", proc.stdout)
        out, _ = self.vg("sql", "SELECT COUNT(*) FROM nodes")
        self.assertEqual(out["rows"][0][0], 1, "the index must be left as it was")


class EditTest(VaultFixture):
    FILES = {
        "Topic/alpha.md": note("Alpha widget", "The alpha widget.\n\nSecond   paragraph, spaced.",
                               keywords=["hardware"], extra_fm="\nupdated: 2020-01-01\ncustom:  kept as is"),
        "Topic/beta.md": note("Beta gadget", "The beta gadget."),
        "SAP/internal.md": note("Employer note", "Not ours to write."),
    }
    CONFIG = {"readOnlyPrefixes": ["SAP/"]}

    def raw(self, path):
        out, _ = self.vg("read", path, "--raw")
        return out["content"], out["hash"]

    def edit(self, path, text, expect, ok=True):
        file = os.path.join(self.tmp, "edit.md")
        with open(file, "w") as fh:
            fh.write(text)
        return self.vg("edit", path, "--expect", expect, "--file", file, expect_ok=ok)

    def test_read_raw_returns_the_hash_edit_checks(self):
        content, digest = self.raw("Topic/alpha.md")
        self.assertEqual(content, self.read("Topic/alpha.md"))
        self.assertEqual(len(digest), 16)

    def test_an_edit_writes_untouched_text_as_is_and_sets_updated(self):
        content, digest = self.raw("Topic/alpha.md")
        new = content.replace("The alpha widget.", "The alpha widget, revised.")
        out, _ = self.edit("Topic/alpha.md", new, digest)
        self.assertEqual(out["status"], "updated")
        written = self.read("Topic/alpha.md")
        self.assertIn("custom:  kept as is", written)
        self.assertIn("Second   paragraph, spaced.", written)
        self.assertNotIn("updated: 2020-01-01", written)
        self.assertEqual(written.replace("updated: " + written.split("updated: ")[1][:10], "updated: 2020-01-01"),
                         new)

    def test_an_added_strong_link_is_reciprocated_and_indexed(self):
        content, digest = self.raw("Topic/alpha.md")
        new = content.replace("custom:  kept as is",
                              "custom:  kept as is\nlinks:\n  - target: Topic/beta.md\n    rel: depends-on\n    weight: 0.9")
        out, _ = self.edit("Topic/alpha.md", new, digest)
        self.assertEqual(out["links_added"], 1)
        self.assertEqual(out["backlinked"], ["Topic/beta.md"])
        self.assertIn("required-by", self.read("Topic/beta.md"))
        found, _ = self.vg("search", "revised widget")  # unrelated term: index is consistent
        self.assertIn("results", found)
        node, _ = self.vg("node", "Topic/alpha.md")
        self.assertEqual([e["path"] for e in node["outgoing"]], ["Topic/beta.md"])

    def test_a_stale_hash_is_refused_and_nothing_is_written(self):
        content, _ = self.raw("Topic/alpha.md")
        before = self.read("Topic/alpha.md")
        out, proc = self.edit("Topic/alpha.md", content + "\nmore", "0000000000000000", ok=False)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(out["error"], "changed")
        self.assertEqual(self.read("Topic/alpha.md"), before)

    def test_a_read_only_note_is_refused(self):
        content, digest = self.raw("SAP/internal.md")
        before = self.read("SAP/internal.md")
        _, proc = self.edit("SAP/internal.md", content + "\nmore", digest, ok=False)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(self.read("SAP/internal.md"), before)

    def test_a_strong_relates_to_or_unknown_relation_is_refused_before_writing(self):
        for rel, weight in (("relates-to", "0.8"), ("frobnicates", "0.6")):
            content, digest = self.raw("Topic/alpha.md")
            before = self.read("Topic/alpha.md")
            new = content.replace("custom:  kept as is",
                                  f"custom:  kept as is\nlinks:\n  - target: Topic/beta.md\n    rel: {rel}\n    weight: {weight}")
            _, proc = self.edit("Topic/alpha.md", new, digest, ok=False)
            self.assertEqual(proc.returncode, 2, rel)
            self.assertEqual(self.read("Topic/alpha.md"), before, rel)

    def test_an_edit_never_creates_a_note(self):
        _, proc = self.edit("Topic/nonexistent-zzz.md", note("New", "x"), "0000000000000000", ok=False)
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(os.path.exists(os.path.join(self.vault, "Topic/nonexistent-zzz.md")))


if __name__ == "__main__":
    unittest.main()
