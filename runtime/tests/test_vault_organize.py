"""Curation writes (organize.py): move, delete, merge, inbox, supersession pairs and the global
keyword/tag lists. Each write is checked for consistency: the index after the in-place update must
equal what a full reindex of the changed files produces."""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vaultfixture import VaultFixture, note  # noqa: E402

from specitout.vault.organize import retarget_text  # noqa: E402

KEYWORDS_MD = """# Vault keywords

## Domains
| keyword | n | scope |
|---|---|---|
| vault | 3 | This vault |
| containers | 2 | Podman and Docker |
"""

TAGS_MD = """# Tags

## General

| Tag | Description |
|---|---|
| `#infra` | Infrastructure |
"""


class OrganizeTests(VaultFixture):
    FILES = {
        "0-Inbox/podman-dns.md": note("Podman DNS fails rootless", "Use netavark. See [[graph-notes]].",
                                      type_="memory", keywords=["containers"], tags=["infra"],
                                      links=[("graph-notes", "relates-to", 0.4)]),
        "Areas/Infra/graph-notes.md": note("Graph notes", "Links: [[0-Inbox/podman-dns|the DNS note]] and [[podman-dns]].",
                                           keywords=["vault"], links=[("podman-dns", "explains", 0.8)]),
        "Areas/Infra/old-ports.md": note("Old ports", "Ports below 1024 need sysctl.", type_="memory",
                                         keywords=["containers"], tags=["infra"],
                                         links=[("graph-notes", "relates-to", 0.3)]),
        "Memory/new-ports.md": note("New ports", "Use the sysctl or a high port.", type_="memory",
                                    keywords=["containers", "vault"],
                                    links=[("old-ports", "supersedes", 0.9), ("podman-dns", "uses", 0.6)],
                                    extra_fm="\nsupersedes: old-ports"),
        "Areas/Infra/uses-old.md": note("Uses old", "Depends on [[old-ports]].", keywords=["vault"],
                                        links=[("old-ports", "depends-on", 0.7)]),
        "SAP/mirror.md": note("Mirror", "Mentions [[old-ports]].", keywords=["vault"],
                              links=[("old-ports", "relates-to", 0.3)]),
        "KEYWORDS.md": KEYWORDS_MD,
        "tags.md": TAGS_MD,
    }
    CONFIG = {"readOnlyPrefixes": ["SAP/"]}

    def snapshot(self):
        db = self.db()
        nodes = sorted(r["path"] for r in db.all("SELECT path FROM nodes"))
        edges = sorted((r["src_path"], r["dst_path"], r["rel"]) for r in db.all("SELECT src_path, dst_path, rel FROM edges"))
        kws = sorted((r["path"], r["keyword"]) for r in db.all("SELECT path, keyword FROM keywords"))
        return nodes, edges, kws

    def assert_consistent(self):
        before = self.snapshot()
        self.index(full=True)
        self.assertEqual(before, self.snapshot())

    def test_move_dry_run_then_apply_rewrites_path_references(self):
        dry, _ = self.vg("move", "podman-dns", "Areas/Infra")
        self.assertFalse(dry["apply"])
        self.assertEqual(dry["to"], "Areas/Infra/podman-dns.md")
        self.assertTrue(os.path.exists(os.path.join(self.vault, "0-Inbox/podman-dns.md")))
        done, _ = self.vg("move", "podman-dns", "Areas/Infra", "--apply")
        self.assertEqual(done["rewritten"], ["Areas/Infra/graph-notes.md"])
        text = self.read("Areas/Infra/graph-notes.md")
        self.assertIn("[[Areas/Infra/podman-dns|the DNS note]]", text)
        self.assertIn("[[podman-dns]]", text)                      # a name reference stays as it was
        self.assertFalse(os.path.exists(os.path.join(self.vault, "0-Inbox/podman-dns.md")))
        self.assert_consistent()
        node, _ = self.vg("node", "Areas/Infra/graph-notes.md")
        self.assertIn("Areas/Infra/podman-dns.md", [l.get("path") or l.get("target") for l in node["out"]]
                      if "out" in node else str(node))

    def test_rename_rewrites_name_references_and_refuses_clashes(self):
        clash, proc = self.vg("move", "podman-dns", "Areas/Infra", "--name", "graph-notes", "--apply", expect_ok=False)
        self.assertIn("already exists", clash["error"])
        done, _ = self.vg("move", "podman-dns", "Areas/Infra", "--name", "podman-dns-rootless", "--apply")
        self.assertIn("target: podman-dns-rootless", self.read("Areas/Infra/graph-notes.md"))
        self.assertIn("target: podman-dns-rootless", self.read("Memory/new-ports.md"))
        self.assert_consistent()

    def test_read_only_notes_are_never_moved_or_deleted(self):
        out, _ = self.vg("move", "SAP/mirror.md", "Areas", "--apply", expect_ok=False)
        self.assertIn("read-only", out["error"])
        out, _ = self.vg("delete", "SAP/mirror.md", "--apply", expect_ok=False)
        self.assertIn("read-only", out["error"])
        out, _ = self.vg("move", "podman-dns", "SAP", "--apply", expect_ok=False)
        self.assertIn("read-only", out["error"])

    def test_delete_trashes_and_unlinks(self):
        dry, _ = self.vg("delete", "old-ports")
        self.assertEqual(dry["read_only_referrers"], ["SAP/mirror.md"])
        done, _ = self.vg("delete", "old-ports", "--apply")
        self.assertTrue(done["trashed_to"].startswith(".trash/"))
        self.assertTrue(os.path.exists(os.path.join(self.vault, done["trashed_to"])))
        uses = self.read("Areas/Infra/uses-old.md")
        self.assertNotIn("old-ports", uses.split("---")[1])
        self.assertIn("Depends on old-ports.", uses)
        self.assertNotIn("old-ports", self.read("Memory/new-ports.md").split("---")[1])
        self.assertIn("[[old-ports]]", self.read("SAP/mirror.md"))     # read-only: untouched
        self.assert_consistent()

    def test_merge_absorbs_the_superseding_note_into_the_main_note(self):
        dry, _ = self.vg("merge", "old-ports", "new-ports")
        self.assertIn("## Merged from New ports", dry["draft"])
        self.assertNotIn("target: new-ports", dry["draft"])
        self.assertIn("target: podman-dns", dry["draft"])          # the absorbed note's other link
        self.assertIn("status: active", dry["draft"])
        draft = os.path.join(self.tmp, "merged.md")
        with open(draft, "w") as fh:
            fh.write(dry["draft"])
        done, _ = self.vg("merge", "old-ports", "new-ports", "--file", draft, "--expect-keep", dry["keep"]["hash"],
                          "--expect-absorb", dry["absorb"]["hash"], "--apply")
        self.assertTrue(done["merged"])
        self.assertFalse(os.path.exists(os.path.join(self.vault, "Memory/new-ports.md")))
        # podman-dns's reciprocal link to new-ports now points at old-ports.
        self.assert_consistent()
        db = self.db()
        self.assertEqual(db.all("SELECT * FROM edges WHERE dst_path = 'Memory/new-ports.md'"), [])

    def test_merge_refuses_a_stale_preparation(self):
        dry, _ = self.vg("merge", "old-ports", "new-ports")
        self.write("Memory/new-ports.md", self.read("Memory/new-ports.md") + "\nmore\n")
        draft = os.path.join(self.tmp, "merged.md")
        with open(draft, "w") as fh:
            fh.write(dry["draft"])
        out, _ = self.vg("merge", "old-ports", "new-ports", "--file", draft, "--expect-absorb", dry["absorb"]["hash"],
                         "--apply", expect_ok=False)
        self.assertEqual(out["error"], "changed")

    def test_relink_repairs_path_spelled_dangling_links(self):
        self.write("Areas/Infra/stale.md", note("Stale paths", "See [[Old/Place/graph-notes|graph]] and [[Old/nowhere]].",
                                                keywords=["vault"],
                                                links=[("Old/Place/new-ports", "relates-to", 0.4), ("lost-note", "uses", 0.5)]))
        self.write("SAP/stale-ro.md", note("RO stale", "See [[Old/Place/graph-notes]].", keywords=["vault"]))
        self.index(full=True)
        dry, _ = self.vg("relink")
        self.assertFalse(dry["apply"])
        self.assertEqual([n["path"] for n in dry["notes"]], ["Areas/Infra/stale.md"])
        self.assertEqual(dry["references"], 2)
        self.assertEqual([n["path"] for n in dry["read_only"]], ["SAP/stale-ro.md"])
        self.assertIn("Old/nowhere.md", [u["target"] for u in dry["unresolved"]])
        self.assertGreaterEqual(dry["name_only_dangling"], 1)                 # lost-note
        self.assertIn("[[Old/Place/graph-notes|graph]]", self.read("Areas/Infra/stale.md"))
        done, _ = self.vg("relink", "--apply")
        self.assertEqual(done["rewritten"], ["Areas/Infra/stale.md"])
        text = self.read("Areas/Infra/stale.md")
        self.assertIn("[[Areas/Infra/graph-notes|graph]]", text)
        self.assertIn("target: Memory/new-ports", text)
        self.assertIn("[[Old/nowhere]]", text)
        self.assertIn("[[Old/Place/graph-notes]]", self.read("SAP/stale-ro.md"))
        self.assert_consistent()
        again, _ = self.vg("relink")
        self.assertEqual(again["notes"], [])

    def test_supersession_pairs(self):
        out, _ = self.vg("supersessions")
        pair = next(p for p in out["pairs"] if p["newer"]["path"] == "Memory/new-ports.md")
        self.assertEqual(pair["older"]["path"], "Areas/Infra/old-ports.md")
        self.assertIn("supersedes field", pair["sources"])
        self.assertTrue(pair["mergeable"])

    def test_inbox_suggests_folders(self):
        out, _ = self.vg("inbox")
        n = out["notes"][0]
        self.assertEqual(n["path"], "0-Inbox/podman-dns.md")
        folders = [s["folder"] for s in n["suggestions"]]
        self.assertIn("Areas/Infra", folders)
        self.assertIn("Memory", folders)
        self.assertNotIn("0-Inbox", out["folders"])
        self.assertNotIn("SAP", out["folders"])

    def test_terms_list_rename_and_declare(self):
        lst, _ = self.vg("terms", "keyword")
        row = {t["term"]: t for t in lst["terms"]}
        self.assertTrue(row["containers"]["declared"])
        self.assertEqual(row["containers"]["section"], "Domains")
        dry, _ = self.vg("terms", "keyword", "rename", "containers", "podman")
        self.assertEqual(len(dry["notes"]), 3)
        done, _ = self.vg("terms", "keyword", "rename", "containers", "podman", "--apply")
        self.assertEqual(len(done["changed"]), 3)
        self.assertIn("keywords: [podman]", self.read("0-Inbox/podman-dns.md"))
        self.assertIn("| podman | 2 | Podman and Docker |", self.read("KEYWORDS.md"))
        self.assert_consistent()
        self.vg("terms", "tag", "declare", "networking", "--description", "Networks", "--section", "General")
        self.assertIn("| `#networking` | Networks |", self.read("tags.md"))
        tags, _ = self.vg("terms", "tags")
        self.assertIn("networking", [t["term"] for t in tags["terms"] if t["declared"]])
        self.vg("terms", "tag", "drop", "infra", "--apply")
        self.assertNotIn("infra", self.read("Areas/Infra/old-ports.md").split("---")[1])
        self.assertNotIn("#infra", self.read("tags.md"))


class RetargetTextTests(unittest.TestCase):
    def test_forms(self):
        text = ("---\ntitle: T\nsupersedes: [a, Areas/x/old]\nlinks:\n  - target: old\n    rel: uses\n    weight: 0.70\n---\n\n"
                "See [[old]], [[Areas/x/old#Fix|fix]] and ![[old]]; not [[older]].\n")
        out, n = retarget_text(text, "Areas/x/old.md", "B/new.md")
        self.assertEqual(n, 5)
        self.assertIn("target: new", out)
        self.assertIn("supersedes: [a, B/new]", out)
        self.assertIn("[[new]], [[B/new#Fix|fix]] and ![[new]]; not [[older]]", out)
        dropped, n = retarget_text(text, "Areas/x/old.md", None)
        self.assertNotIn("links:", dropped)
        self.assertIn("See old, fix and old; not [[older]].", dropped)


if __name__ == "__main__":
    unittest.main()
