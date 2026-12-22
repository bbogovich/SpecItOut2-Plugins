"""R-VAULT-014.C10, C11 (#35): hybrid fusion beside an all-terms full-text match.

Rank fusion treats both lists' ranks alike, so after a decisive full-text match it filled ranks 2-3
with vector neighbours nothing supported (VP-8, VP-39). With stub vectors at the arctic levels
(floor 0.245, weak 0.397): a vector-only note below the weak level is dropped beside an all-terms
hit, and a strong vector-only note is kept, ahead of weak full-text candidates when no hit covers
every term."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vaultfixture import VaultFixture, note  # noqa: E402

LEVELS = {"floor": 0.245, "weak": 0.397, "source": {"floor": "test", "weak": "test"}}


class HybridFusionTests(VaultFixture):
    FILES = {
        "Areas/psion.md": note("Psion Series 3a", "The Psion Series 3a is a palmtop organiser from 1993."),
        "Areas/handheld.md": note("Handheld notes", "A handheld device with a keyboard."),
        "Areas/palm.md": note("Palm Pilot", "Graffiti input on a pen device."),
        "Areas/epoc.md": note("EPOC operating system", "A multitasking OS for small machines."),
    }

    def seeds(self, term, vec, n=3):
        from specitout.vault import query_context as qc
        with mock.patch.object(qc, "_vector_list", return_value=(vec, "hybrid: stub vectors")), \
                mock.patch("specitout.vault.vectors.thresholds", return_value=LEVELS):
            out, info = qc._hybrid_seeds(self.db(), term, {"_cfg": self.cfg}, n)
        return [r["path"] for r in out["results"]], out, info

    def test_c10_weak_vector_only_dropped_beside_an_all_terms_match(self):
        vec = [("Areas/psion.md", (0.62, "")), ("Areas/palm.md", (0.30, "")), ("Areas/epoc.md", (0.33, ""))]
        paths, out, _ = self.seeds("psion series", vec)
        self.assertEqual(out["match_mode"], "all terms")
        self.assertEqual(paths, ["Areas/psion.md"])

    def test_c11_strong_vector_only_kept_beside_an_all_terms_match(self):
        vec = [("Areas/psion.md", (0.62, "")), ("Areas/epoc.md", (0.50, "")), ("Areas/palm.md", (0.30, ""))]
        paths, _, _ = self.seeds("psion series", vec)
        self.assertEqual(paths, ["Areas/psion.md", "Areas/epoc.md"])

    def test_c11_strong_vector_only_ranks_ahead_of_weak_any_term_hits(self):
        # No note covers every term, so the any-term pass fills full text.
        vec = [("Areas/epoc.md", (0.50, "")), ("Areas/handheld.md", (0.30, "")), ("Areas/palm.md", (0.28, ""))]
        paths, out, _ = self.seeds("handheld organiser keyboard tablet", vec, n=4)
        self.assertEqual(out["match_mode"], "any term")
        self.assertEqual(paths[0], "Areas/epoc.md")
        self.assertIn("Areas/handheld.md", paths)
        self.assertIn("Areas/palm.md", paths)   # without an all-terms match, weak vector-only notes stay

    def test_vector_mode_is_unchanged(self):
        from specitout.vault import query_context as qc
        vec = [("Areas/epoc.md", (0.50, "")), ("Areas/palm.md", (0.30, ""))]
        with mock.patch.object(qc, "_vector_list", return_value=(vec, "hybrid: stub vectors")), \
                mock.patch("specitout.vault.vectors.thresholds", return_value=LEVELS):
            out, _ = qc._hybrid_seeds(self.db(), "psion series", {"_cfg": self.cfg, "retrieval": "vector"}, 3)
        self.assertEqual([r["path"] for r in out["results"]], ["Areas/epoc.md", "Areas/palm.md"])


if __name__ == "__main__":
    unittest.main()
