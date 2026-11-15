"""The index: what it derives from a note, and what it does when the vault changes.

The index is a rebuildable cache, so nothing here protects data — it protects *answers*.
A note that is indexed wrongly is worse than one that is missing, because a query returns
it with confidence.

Run: cd python && python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specitout.vault.db import open_db  # noqa: E402
from vaultfixture import VaultFixture, note  # noqa: E402


class IndexerTest(VaultFixture):
    FILES = {
        "Topic/alpha.md": note("Alpha widget", "The alpha widget design.\n\n## Detail\n\nMore.",
                               links=[("beta", "depends-on", 0.9)], tags=["widgets"],
                               keywords=["hardware"], type_="reference", confidence="verified"),
        "Topic/beta.md": note("Beta gadget", "The beta gadget.", keywords=["hardware"]),
        "Topic/orphan.md": note("Orphan", "Nothing links here."),
    }

    def nodes(self):
        db = open_db(self.cfg["db"])
        try:
            return {r["path"]: r for r in db.all("SELECT * FROM nodes")}
        finally:
            db.close()

    def links(self):
        db = open_db(self.cfg["db"])
        try:
            return db.all("SELECT * FROM edges")
        finally:
            db.close()

    # ── what a note becomes ──────────────────────────────────────────────────

    def test_every_note_is_indexed_with_its_frontmatter(self):
        rows = self.nodes()
        self.assertEqual(set(rows), {"Topic/alpha.md", "Topic/beta.md", "Topic/orphan.md"})
        alpha = rows["Topic/alpha.md"]
        self.assertEqual(alpha["title"], "Alpha widget")
        self.assertEqual(alpha["type"], "reference")
        self.assertEqual(alpha["confidence"], "verified")

    def test_a_typed_link_is_indexed_with_its_relation_and_weight(self):
        found = [l for l in self.links() if l["src_path"] == "Topic/alpha.md"]
        self.assertEqual(len(found), 1, found)
        self.assertEqual(found[0]["rel"], "depends-on")
        self.assertAlmostEqual(float(found[0]["weight"]), 0.9, places=3)

    def test_a_link_resolves_to_the_target_notes_path(self):
        found = [l for l in self.links() if l["src_path"] == "Topic/alpha.md"][0]
        self.assertEqual(found["dst_path"], "Topic/beta.md", "a bare name must resolve to the note's path")

    def test_stats_counts_what_the_index_holds(self):
        out, _ = self.vg("stats")
        self.assertEqual(out.get("nodes"), 3, out)

    # ── keeping up with the vault ────────────────────────────────────────────

    def test_a_new_note_is_picked_up_incrementally(self):
        self.write("Topic/gamma.md", note("Gamma", "New note."))
        self.index()
        self.assertIn("Topic/gamma.md", self.nodes())

    def test_an_edited_note_is_reindexed(self):
        self.write("Topic/beta.md", note("Beta gadget renamed", "Changed."))
        self.index()
        self.assertEqual(self.nodes()["Topic/beta.md"]["title"], "Beta gadget renamed")

    def test_a_deleted_note_leaves_the_index(self):
        self.remove("Topic/orphan.md")
        self.index()
        self.assertNotIn("Topic/orphan.md", self.nodes())

    def test_a_deletion_batched_with_an_edit_is_still_noticed(self):
        # A known divergence in the watcher; the indexer itself must not share it.
        self.remove("Topic/orphan.md")
        self.write("Topic/beta.md", note("Beta gadget", "Edited in the same batch."))
        self.index()
        rows = self.nodes()
        self.assertNotIn("Topic/orphan.md", rows)
        self.assertIn("Edited in the same batch", rows["Topic/beta.md"]["summary"] or "")

    def test_a_full_rebuild_gives_the_same_graph_as_the_incremental_index(self):
        before = ({p: r["title"] for p, r in self.nodes().items()},
                  sorted((l["src_path"], l["dst_path"], l["rel"]) for l in self.links()))
        self.index(full=True)
        after = ({p: r["title"] for p, r in self.nodes().items()},
                 sorted((l["src_path"], l["dst_path"], l["rel"]) for l in self.links()))
        self.assertEqual(before, after)

    def test_reindexing_an_unchanged_vault_changes_nothing(self):
        before = self.nodes()
        self.index()
        self.assertEqual({p: dict(r) for p, r in before.items()},
                         {p: dict(r) for p, r in self.nodes().items()})

    # ── malformed input must not take the index down ─────────────────────────

    def test_a_note_with_broken_frontmatter_is_indexed_not_fatal(self):
        self.write("Topic/broken.md", "---\ntitle: [unclosed\nlinks: - nonsense\n---\n\nBody text.\n")
        self.index()
        self.assertIn("Topic/broken.md", self.nodes(), "one bad note must not stop the index")

    def test_a_link_to_a_missing_note_does_not_lose_the_source(self):
        self.write("Topic/dangler.md", note("Dangler", "Points nowhere.",
                                            links=[("no-such-note", "relates-to", 0.4)]))
        self.index()
        self.assertIn("Topic/dangler.md", self.nodes())

    def test_a_file_that_is_not_markdown_is_ignored(self):
        self.write("Topic/data.txt", "not a note")
        self.index()
        self.assertNotIn("Topic/data.txt", self.nodes())


if __name__ == "__main__":
    unittest.main()
