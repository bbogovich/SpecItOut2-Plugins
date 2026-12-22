"""#37: latest-result questions and the text the embedder is given.

- R-VAULT-010.C7 (VP-28, TC-4): a question asking for the latest result breaks near-ties between notes of the same
  type by their `updated` date, newest first, and says so in `recency`.
- R-VAULT-013.C12-C14 (VP-31, VP-34, TC-6): figures and symbols are left out of the embedded text (the note and its
  full-text row unchanged); a formula-dense chunk is embedded behind its heading and the note's summary; a change to
  the embedded text invalidates the chunk's vector, so the next pass re-embeds it.
"""
from __future__ import annotations

import os
import sqlite3
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vaultfixture import VaultFixture, note  # noqa: E402

from specitout.vault import vectors  # noqa: E402
from specitout.vault.indexer import index_vault  # noqa: E402
from specitout.vault.query_search import latest_first  # noqa: E402

EVAL_BODY = "Retrieval evaluation of the baseline set with chunk headers and hybrid fusion measured."


class LatestResultTests(VaultFixture):
    CONFIG = {"embedder": {"enabled": False}}
    FILES = {
        # b is a little longer, so a scores a little higher, within the near-tie band.
        "0-Inbox/a-retrieval-evaluation.md": note("Retrieval evaluation", EVAL_BODY, type_="finding"),
        "0-Inbox/b-retrieval-evaluation.md": note("Retrieval evaluation", EVAL_BODY + " Notes taken in the afternoon.",
                                                  type_="finding"),
    }

    def setUp(self):
        super().setUp()
        now = time.time()
        # a is a month older than b.
        os.utime(os.path.join(self.vault, "0-Inbox/a-retrieval-evaluation.md"), (now - 31 * 86400, now - 31 * 86400))
        os.utime(os.path.join(self.vault, "0-Inbox/b-retrieval-evaluation.md"), (now - 86400, now - 86400))
        self.index(full=True)

    def test_latest_question_puts_the_newer_note_first(self):
        out, _ = self.vg("search", "latest retrieval evaluation", env={"VG_EMBEDDER": "off"})
        self.assertEqual([r["path"] for r in out["results"]][:2],
                         ["0-Inbox/b-retrieval-evaluation.md", "0-Inbox/a-retrieval-evaluation.md"])
        self.assertIn("newest first", out["recency"]["order"])
        ctx, _ = self.vg("context", "latest retrieval evaluation", env={"VG_EMBEDDER": "off"})
        self.assertEqual(ctx["matches"][0]["path"], "0-Inbox/b-retrieval-evaluation.md")
        self.assertIn("updated", ctx["recency"]["order"])

    def test_other_questions_keep_the_score_order(self):
        out, _ = self.vg("search", "retrieval evaluation", env={"VG_EMBEDDER": "off"})
        self.assertEqual([r["path"] for r in out["results"]][:2],
                         ["0-Inbox/a-retrieval-evaluation.md", "0-Inbox/b-retrieval-evaluation.md"])
        self.assertNotIn("recency", out)
        a, b = out["results"][0]["score"], out["results"][1]["score"]
        self.assertGreater(a, b)
        self.assertGreaterEqual(b, a * 0.9)          # a near-tie, which only a latest question reorders

    def test_only_near_ties_of_one_type_move(self):
        rows = [{"p": "old", "s": 10.0, "t": "finding", "u": "2026-01-01"},
                {"p": "other", "s": 9.5, "t": "memory", "u": "2026-12-01"},
                {"p": "new", "s": 9.2, "t": "finding", "u": "2026-12-01"},
                {"p": "far", "s": 5.0, "t": "finding", "u": "2026-12-20"}]
        out = latest_first(rows, lambda r: r["s"], lambda r: r["t"], lambda r: r["u"])
        self.assertEqual([r["p"] for r in out], ["new", "other", "old", "far"])


class StubEmbedder:
    """Records what it is asked to embed; every vector is the same unit vector."""
    model = "stub-model"
    reason = None
    available = True
    conf = {"command": "stub", "model": "stub-model"}

    def __init__(self):
        self.texts: list[str] = []

    def _call(self, req):
        return {"dim": 4}

    def embed(self, texts, batch=64):
        self.texts += list(texts)
        return [vectors.pack([1.0, 0.0, 0.0, 0.0]) for _ in texts]

    def close(self):
        pass


FIGURES = ("Retrieval evaluation of chunk headers on the baseline set.\n\n"
           "## Prose\nThe headers helped questions that name a section, measured on logged queries.\n\n"
           "## Figures\nhit@1 0.41 → 0.47, recall@3 0.62 → 0.71, MRR 0.52 ±0.02 (59/59)\n")


class EmbeddedTextTests(VaultFixture):
    CONFIG = {"embedder": {"enabled": False}}
    FILES = {"0-Inbox/headers-eval.md": note("Chunk headers evaluation", FIGURES, type_="finding")}

    def run_index(self, stub, full=False):
        return index_vault(self.cfg, full=full, quiet=True, embedder=stub)

    def test_symbols_are_left_out_and_the_note_is_unchanged(self):
        self.assertEqual(vectors.embed_text("recall@3 0.62 → 0.71"), "recall@3")
        stub = StubEmbedder()
        self.run_index(stub, full=True)
        joined = "\n".join(stub.texts)
        for gone in ("0.62", "0.71", "→", "±0.02", "59/59"):
            self.assertNotIn(gone, joined)
        self.assertIn("recall@3", joined)
        self.assertIn("0.62 → 0.71", self.read("0-Inbox/headers-eval.md"))
        con = sqlite3.connect(self.cfg["db"])
        body = con.execute("SELECT body FROM node_fts WHERE path = ?", ("0-Inbox/headers-eval.md",)).fetchone()[0]
        con.close()
        self.assertIn("recall@3 0.62 → 0.71", body)

    def test_formula_dense_chunk_gets_heading_and_summary(self):
        stub = StubEmbedder()
        self.run_index(stub, full=True)
        figures = [t for t in stub.texts if "hit@1" in t]
        self.assertEqual(len(figures), 1)
        self.assertIn("Figures\nRetrieval evaluation of chunk headers on the baseline set.\nhit@1", figures[0])
        prose = [t for t in stub.texts if "headers helped" in t][0]
        self.assertNotIn("Retrieval evaluation of chunk headers on the baseline set.", prose)
        chunks = vectors.chunk_note("Chunk headers evaluation", [], FIGURES.replace("\n\n", "\n\n", 1))
        self.assertEqual([c.get("dense", False) for c in chunks], [False, False, True])

    def test_changed_embedded_text_is_re_embedded_at_the_next_sync(self):
        first = StubEmbedder()
        self.run_index(first, full=True)
        self.assertEqual(len(first.texts), 3)
        again = StubEmbedder()
        self.run_index(again)                      # nothing changed: nothing re-embedded
        self.assertEqual(again.texts, [])
        rule, text = vectors.EMBED_RULE, vectors.embed_text
        try:
            vectors.EMBED_RULE = "test-rule-2"
            vectors.embed_text = lambda t: text(t).replace("helped", "HELPED")
            changed = StubEmbedder()
            out = self.run_index(changed)          # an incremental pass, as `vectors sync` runs
            self.assertEqual(len(changed.texts), 1)
            self.assertIn("HELPED", changed.texts[0])
            self.assertEqual(out["vectors"]["pending"], 0)
        finally:
            vectors.EMBED_RULE, vectors.embed_text = rule, text


if __name__ == "__main__":
    unittest.main()
