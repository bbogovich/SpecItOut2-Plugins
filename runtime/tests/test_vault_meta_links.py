"""Keywords, tags and links can be repaired after capture (R-VAULT-038, R-VAULT-039).

Agents captured notes without keywords and had no command to add them afterwards; links
could be added but not removed or re-typed, `vg link` wrote no reciprocal links, and a link
to a note that does not exist was written silently. Each test here runs the CLI as an agent
would.

Run: cd python && python3 -m unittest test_vault_meta_links -v   (from python/tests)
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specitout.vault.frontmatter import parse_note  # noqa: E402
from vaultfixture import VaultFixture, note  # noqa: E402

BARE = """---
title: Bare note
type: memory
tags: [memory, ai-note]
status: active
confidence: verified
created: 2026-10-01
updated: 2026-10-01
links:
  - target: alpha
    rel: relates-to
    weight: 0.30
---

# Bare note

Body text   with odd   spacing, kept exactly.
"""

BLOCK_LIST = """---
title: Block list note
keywords:
  - hardware
  - widgets
updated: 2026-10-01
---

Body.
"""


class MetaTest(VaultFixture):
    FILES = {
        "Topic/alpha.md": note("Alpha widget", "The alpha widget.", keywords=["hardware"]),
        "Memory/bare.md": BARE,
        "Topic/block.md": BLOCK_LIST,
        "SAP/internal.md": note("Employer note", "Not ours to write."),
    }
    CONFIG = {"readOnlyPrefixes": ["SAP/"]}

    def fm(self, rel):
        return parse_note(self.read(rel))["frontmatter"]

    def test_capture_without_keywords_is_refused_naming_keywords(self):
        # R-VAULT-016.C7 (#41): it was a warning naming `vg meta`; such notes piled up in the inbox.
        out, proc = self.vg("capture", "Unscoped finding", "--body", "x", expect_ok=False)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("--keywords", out["error"])

    def test_add_keywords_changes_only_that_line_and_updated(self):
        before = self.read("Memory/bare.md")
        out, _ = self.vg("meta", "bare", "--add-keywords", "hardware,widgets")
        self.assertTrue(out["changed"], out)
        self.assertEqual(out["keywords"], ["hardware", "widgets"])
        after = self.read("Memory/bare.md")
        def without(text, *prefixes):
            return [line for line in text.splitlines() if not line.startswith(prefixes)]
        # Apart from the new keywords line and the updated stamp, every line is as it was.
        self.assertEqual(without(after, "keywords:", "updated:"), without(before, "updated:"))
        self.assertIn("keywords: [hardware, widgets]\nlinks:", after)  # placed before the links block
        self.assertIn("Body text   with odd   spacing, kept exactly.", after)
        self.assertIn("    weight: 0.30", after)  # the links block is not reformatted
        self.assertNotIn("warning", out)

    def test_the_new_keyword_scopes_queries_at_once(self):
        self.vg("meta", "bare", "--add-keywords", "hardware")
        out, _ = self.vg("search", "Bare", "--keyword", "hardware")
        self.assertIn("Memory/bare.md", [r["path"] for r in out["results"]])

    def test_repeating_is_a_no_op_that_does_not_write(self):
        self.vg("meta", "bare", "--add-keywords", "hardware")
        text = self.read("Memory/bare.md")
        out, _ = self.vg("meta", "bare", "--add-keywords", "hardware")
        self.assertFalse(out["changed"])
        self.assertEqual(out["unchanged"], ["keyword hardware already present"])
        self.assertEqual(self.read("Memory/bare.md"), text)

    def test_removing_the_last_keyword_warns(self):
        out, _ = self.vg("meta", "alpha", "--remove-keywords", "hardware")
        self.assertTrue(out["changed"])
        self.assertEqual(out["keywords"], [])
        self.assertIn("invisible", out["warning"])
        self.assertNotIn("keywords", self.fm("Topic/alpha.md"))

    def test_block_list_keywords_are_replaced_in_place(self):
        out, _ = self.vg("meta", "block", "--remove-keywords", "widgets", "--add-keywords", "gadgets")
        self.assertEqual(out["keywords"], ["hardware", "gadgets"])
        text = self.read("Topic/block.md")
        self.assertIn("keywords: [hardware, gadgets]", text)
        self.assertNotIn("  - widgets", text)
        self.assertEqual(self.fm("Topic/block.md")["title"], "Block list note")

    def test_tags_are_added_and_removed(self):
        out, _ = self.vg("meta", "bare", "--add-tags", "#gamedev", "--remove-tags", "ai-note")
        self.assertEqual(out["tags"], ["memory", "gamedev"])
        self.assertIn("tags: [memory, gamedev]", self.read("Memory/bare.md"))

    def test_an_unknown_keyword_is_written_and_named(self):
        out, _ = self.vg("meta", "bare", "--add-keywords", "nosuchkeyword")
        self.assertTrue(out["changed"])
        self.assertIn("nosuchkeyword", out["warning"])

    def test_refusals_write_nothing(self):
        for args in (["meta", "SAP/internal.md", "--add-keywords", "hardware"],
                     ["meta", "nosuchnote", "--add-keywords", "hardware"],
                     ["meta", "bare"]):
            before = self.read("SAP/internal.md"), self.read("Memory/bare.md")
            out, proc = self.vg(*args, expect_ok=False)
            self.assertEqual(proc.returncode, 2, (args, proc.stdout))
            self.assertIn("error", out)
            self.assertEqual((self.read("SAP/internal.md"), self.read("Memory/bare.md")), before)


class LinkTest(VaultFixture):
    FILES = {
        "Topic/alpha.md": note("Alpha widget", "The alpha widget.", keywords=["hardware"]),
        "Topic/beta.md": note("Beta gadget", "The beta gadget.", keywords=["hardware"]),
        "SAP/internal.md": note("Employer note", "Not ours to write."),
    }
    CONFIG = {"readOnlyPrefixes": ["SAP/"]}

    def links(self, rel):
        return [(l["target"], l["rel"], l["weight"]) for l in parse_note(self.read(rel))["links"]]

    def test_a_strong_link_is_reciprocated(self):
        out, _ = self.vg("link", "alpha", "beta:depends-on:0.8")
        self.assertEqual(out["backlinked"], ["Topic/beta.md"])
        self.assertIn(("alpha", "required-by", 0.8), self.links("Topic/beta.md"))

    def test_a_weak_link_is_not_reciprocated(self):
        out, _ = self.vg("link", "alpha", "beta:relates-to:0.3")
        self.assertEqual(out["backlinked"], [])
        self.assertEqual(self.links("Topic/beta.md"), [])

    def test_a_second_relation_is_added_beside_and_reported(self):
        self.vg("link", "alpha", "beta:depends-on:0.8")
        out, _ = self.vg("link", "alpha", "beta:implements:0.8")
        self.assertEqual(out["results"][0]["existing_rels"], ["depends-on"])
        self.assertEqual(sorted(r for _, r, _ in self.links("Topic/alpha.md")), ["depends-on", "implements"])

    def test_replace_changes_the_relation(self):
        self.vg("link", "alpha", "beta:depends-on:0.8")
        out, _ = self.vg("link", "alpha", "--replace", "beta:implements:0.8")
        self.assertEqual(out["results"][0]["replaced"], [{"rel": "depends-on", "weight": 0.8}])
        self.assertEqual(self.links("Topic/alpha.md"), [("beta", "implements", 0.8)])

    def test_unlink_removes_and_keeps_the_reciprocal(self):
        self.vg("link", "alpha", "beta:depends-on:0.8")
        out, _ = self.vg("unlink", "alpha", "beta")
        self.assertTrue(out["changed"])
        self.assertEqual(out["removed"], [{"target": "beta", "rel": "depends-on", "weight": 0.8}])
        self.assertEqual(out["reciprocals_kept"], ["Topic/beta.md"])
        self.assertEqual(self.links("Topic/alpha.md"), [])
        self.assertIn(("alpha", "required-by", 0.8), self.links("Topic/beta.md"))
        again, _ = self.vg("unlink", "alpha", "beta")
        self.assertFalse(again["changed"])

    def test_unlink_by_relation_keeps_other_relations(self):
        self.vg("link", "alpha", "beta:depends-on:0.8", "beta:implements:0.7")
        self.vg("unlink", "alpha", "beta:implements")
        self.assertEqual(self.links("Topic/alpha.md"), [("beta", "depends-on", 0.8)])

    def test_a_dangling_target_is_refused_everywhere(self):
        for args in (["link", "alpha", "betta:depends-on:0.8"],
                     ["memory", "D", "--why", "w", "--link", "betta:relates-to:0.4"],
                     ["capture", "C", "--keywords", "widgets", "--link", ":relates-to:0.4"]):
            out, proc = self.vg(*args, expect_ok=False)
            if args[0] == "capture":
                # An empty target (a shell that ate $VAR) is dropped, never written as a link.
                self.assertEqual(proc.returncode, 0, proc.stdout)
                self.assertEqual(out["links"], 0)
                continue
            self.assertEqual(proc.returncode, 2, (args, proc.stdout))
            self.assertIn("betta", out["error"])
            self.assertIn("beta", out["error"])  # the nearest note is named
        self.assertEqual(self.links("Topic/alpha.md"), [])
        self.assertFalse(any(p.endswith("/d.md") for p in self._all_paths()))

    def test_allow_dangling_writes_a_forward_reference(self):
        out, _ = self.vg("link", "alpha", "future-note:depends-on:0.8", "--allow-dangling")
        self.assertTrue(out["results"][0]["changed"])
        self.assertEqual(self.links("Topic/alpha.md"), [("future-note", "depends-on", 0.8)])

    def test_unlink_refuses_a_read_only_note(self):
        _, proc = self.vg("unlink", "SAP/internal.md", "alpha", expect_ok=False)
        self.assertEqual(proc.returncode, 2)

    def _all_paths(self):
        import os
        return [os.path.join(d, f) for d, _, fs in os.walk(self.vault) for f in fs]


if __name__ == "__main__":
    unittest.main()
