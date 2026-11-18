"""Retrieval signals from the 2026-11-15 proposals: hubs carry no vectors (VP-10), per-result term
coverage and a weak flag for single-term any-term answers (VP-9), and the opt-in phrase pass."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vaultfixture import VaultFixture, note  # noqa: E402


class HubVectorTests(VaultFixture):
    FILES = {
        "tags.md": note("Tags", "Game Development: arcade, rpg, engines."),
        "Areas/games-index.md": note("Games", "Everything about games."),
        "Areas/map.md": note("Map", "A map of content.", type_="index"),
        "Areas/answer.md": note("Answer", "The arcade loop runs at a fixed timestep.", keywords=["gamedev"]),
    }

    def chunks(self, rel):
        return self.db().get("SELECT COUNT(*) AS c FROM chunks WHERE path = ?", rel)["c"]

    def test_hubs_are_not_chunked(self):
        self.assertEqual([self.chunks(p) for p in ("tags.md", "Areas/games-index.md", "Areas/map.md")], [0, 0, 0])
        self.assertGreater(self.chunks("Areas/answer.md"), 0)

    def test_stale_hub_chunks_are_dropped_and_hubs_are_not_reindexed_every_run(self):
        from specitout.vault.db import open_db
        db = open_db(self.cfg["db"])
        db.run("INSERT INTO chunks (path, idx, heading, hash, vec) VALUES ('tags.md', 0, '', 'h', NULL)")
        db.close()
        summary = self.index()
        self.assertEqual(self.chunks("tags.md"), 0)
        self.assertEqual(summary["indexed"], 0)   # unchanged hubs are skipped, not re-indexed


class TermCoverageTests(VaultFixture):
    FILES = {
        "Areas/space-alias.md": note("Space-free alias", "The alias is space-free so the shell splits it."),
        "Areas/space-key.md": note("Space key", "The space key fires."),
        "Areas/invaders-game.md": note("Arcade shooter", "Space Invaders clone: the space invaders march down."),
        "Areas/apart.md": note("Apart", "Space is big. Much later in the note: invaders arrived."),
    }

    def test_results_report_terms_matched(self):
        data, _ = self.vg("search", "space invaders")
        self.assertEqual(data["terms"], 2)
        self.assertTrue(all(r["terms_matched"] == 2 for r in data["results"]))
        self.assertNotIn("weak_match", data)

    def test_single_term_fallback_is_weak(self):
        data, _ = self.vg("search", "space galaxians")
        self.assertEqual(data["match_mode"], "any term")
        self.assertTrue(data["weak_match"])
        self.assertTrue(all(r["terms_matched"] <= 1 for r in data["results"]))
        ctx, _ = self.vg("context", "space galaxians", "--retrieval", "text")
        self.assertTrue(ctx["retrieval"]["weak_match"])

    def test_phrase_first_prefers_the_adjacent_name(self):
        data, _ = self.vg("search", "Space Invaders", env={"VG_PHRASE_FIRST": "1"})
        self.assertEqual([r["path"] for r in data["results"]], ["Areas/invaders-game.md"])
        plain, _ = self.vg("search", "Space Invaders")
        self.assertEqual(len(plain["results"]), 2)   # without the switch, both notes with both words


class RerankRoutingTests(VaultFixture):
    """RAG review: the cross-encoder only re-orders natural-language questions, and judges the section
    that holds the query's terms; it is off unless enabled."""
    FILES = {"Areas/long.md": note("Long note", "Intro about gardening.\n\n## Setup\n\nNothing here.\n\n"
                                   "## Certificates\n\nCaddy renews HTTPS certificates through ACME automatically.")}

    def test_question_routing(self):
        from specitout.vault.query import question_like
        self.assertTrue(question_like("How can a web server renew HTTPS certificates automatically?"))
        self.assertTrue(question_like("why does the build fail"))
        for literal in ("docs/MACOS_NATIVE_EVALUATION.md", "edge_rel", "apple compiler webassembly",
                        "https://acme-v02.api.letsencrypt.org/directory"):
            self.assertFalse(question_like(literal), literal)

    def test_passage_is_the_section_with_the_query_terms(self):
        from specitout.vault.query import _passage, query_terms
        text = _passage(self.cfg, "Areas/long.md", None, query_terms("renew HTTPS certificates"))
        self.assertTrue(text.startswith("Long note\n## Certificates"), text)
        self.assertIn("## Setup", _passage(self.cfg, "Areas/long.md", "Setup"))

    def test_reranker_is_off_by_default(self):
        import os
        from specitout.vault.vectors import reranker_config
        os.environ.pop("VG_RERANK", None)
        self.assertFalse(reranker_config({})["enabled"])
        self.assertTrue(reranker_config({"reranker": {"enabled": True}})["enabled"])
        os.environ["VG_RERANK"] = "off"
        try:
            self.assertFalse(reranker_config({"reranker": {"enabled": True}})["enabled"])
        finally:
            os.environ.pop("VG_RERANK", None)


if __name__ == "__main__":
    unittest.main()
