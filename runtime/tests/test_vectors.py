"""Chunk vectors, coverage ranking, fused seeds, near-copy checks and catch-up (R-VAULT-007, -008,
-027, -043 … -047). Tests that need the embedder skip when it is not installed
(SIO-Vault scripts/setup_embedder.sh); the full-text fallback is always tested."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PY_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PY_ROOT))

from specitout.vault import vectors  # noqa: E402
from specitout.vault.query import coverage, query_terms  # noqa: E402

EMBEDDER = vectors.Embedder({})
HAVE_EMBEDDER = EMBEDDER.available
EMBEDDER.close()

NOTES = {
    "Memory/podman-dns.md": ("Rootless containers could not resolve names", ["containers"],
                             "## Cause\nThe aardvark-dns package was missing, so netavark had no resolver.\n\n"
                             "## Fix\nInstall aardvark-dns and restart the container network."),
    "Memory/vim.md": ("Vim editor keybindings", ["editor"],
                      "## Modes\nNormal, insert and visual modes.\n\n## Saving\nUse :w to write the buffer."),
    "Memory/sourdough.md": ("Baking sourdough bread", ["food"],
                            "## Starter\nFeed the starter daily with flour and water.\n\n## Proof\nProof overnight in the fridge."),
}


def note(title, keywords, body):
    return (f"---\ntitle: {json.dumps(title)}\ntype: memory\nkeywords: [{', '.join(keywords)}]\nstatus: active\n"
            f"confidence: verified\n---\n\n# {title}\n\n{body}\n")


class Vault:
    def __init__(self):
        self.dir = Path(tempfile.mkdtemp())
        self.vault = self.dir / "vault"
        self.vault.mkdir()
        self.db = self.dir / "index.sqlite"
        self.cfg = self.dir / "config.json"
        self.cfg.write_text(json.dumps({"vault": str(self.vault), "db": str(self.db), "exclude": {"folders": []}}))
        for rel, (t, k, b) in NOTES.items():
            self.write(rel, note(t, k, b))

    def write(self, rel, text):
        p = self.vault / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def vg(self, *args, embedder=True):
        env = {**os.environ, "PYTHONPATH": str(PY_ROOT), "VG_CONFIG": str(self.cfg), "VG_LOG_ENABLED": "0"}
        if not embedder:
            env["VG_EMBEDDER"] = "off"
        r = subprocess.run([sys.executable, "-m", "specitout.vault", *args], capture_output=True, text=True,
                           env=env, timeout=120)
        try:
            return json.loads(r.stdout)
        except json.JSONDecodeError:
            return {"_raw": r.stdout, "_err": r.stderr, "_code": r.returncode}

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)


class TestChunking(unittest.TestCase):
    def test_heading_chunks_carry_title_and_keywords(self):
        c = vectors.chunk_note("Title", ["k1", "k2"], "intro text\n\n## A\nalpha\n\n## B\nbeta\n```\n# not a heading\n```")
        self.assertEqual([x["heading"] for x in c], ["", "A", "B"])
        self.assertTrue(all(x["text"].startswith("Title\nk1, k2") for x in c))
        self.assertIn("# not a heading", c[2]["text"])   # fenced code stays in its section

    def test_empty_note_still_has_one_chunk(self):
        self.assertEqual(len(vectors.chunk_note("Only a title", [], "")), 1)

    def test_editing_one_section_changes_only_its_hash(self):
        a = vectors.chunk_note("T", [], "## A\none\n\n## B\ntwo")
        b = vectors.chunk_note("T", [], "## A\none\n\n## B\nTWO")
        self.assertEqual(a[0]["hash"], b[0]["hash"])
        self.assertNotEqual(a[1]["hash"], b[1]["hash"])


class TestThresholds(unittest.TestCase):
    """Vector floor and weak-match level: per index and model, overridable by config and environment."""

    def setUp(self):
        from specitout.vault.db import open_db, set_meta
        self.dir = Path(tempfile.mkdtemp())
        self.db = open_db(str(self.dir / "index.sqlite"), create=True)
        set_meta(self.db, "embed_model", "arctic")
        self.set_meta = set_meta
        self.saved = {k: os.environ.pop(k) for k in ("VG_VECTOR_FLOOR", "VG_WEAK_AT") if k in os.environ}

    def tearDown(self):
        self.db.close()
        shutil.rmtree(self.dir, ignore_errors=True)
        for k in ("VG_VECTOR_FLOOR", "VG_WEAK_AT"):
            os.environ.pop(k, None)
        os.environ.update(self.saved)

    def test_defaults_without_a_calibration(self):
        self.assertEqual(vectors.thresholds(self.db), {"floor": 0.60, "weak": 0.70, "source": {"floor": "default", "weak": "default"}})
        self.assertEqual(vectors.thresholds(), {"floor": 0.60, "weak": 0.70, "source": {"floor": "default", "weak": "default"}})

    def test_index_calibration_for_the_model_it_holds(self):
        vectors.store_thresholds(self.db, "arctic", 0.2561, 0.397, method="test")
        self.assertEqual(vectors.thresholds(self.db), {"floor": 0.256, "weak": 0.397, "source": {"floor": "index", "weak": "index"}})

    def test_calibration_for_another_model_is_ignored(self):
        vectors.store_thresholds(self.db, "bge-small-en-v1.5", 0.25, 0.39)
        self.assertEqual(vectors.thresholds(self.db)["source"], {"floor": "default", "weak": "default"})

    def test_malformed_calibration_is_ignored(self):
        self.set_meta(self.db, vectors.THRESHOLDS_META, "{not json")
        self.assertEqual(vectors.thresholds(self.db)["source"], {"floor": "default", "weak": "default"})
        self.set_meta(self.db, vectors.THRESHOLDS_META, json.dumps({"model": "arctic", "floor": "x", "weak": 0.4}))
        self.assertEqual(vectors.thresholds(self.db)["source"], {"floor": "default", "weak": "default"})

    def test_config_then_environment_override_the_index(self):
        vectors.store_thresholds(self.db, "arctic", 0.25, 0.39)
        cfg = {"embedder": {"weakAt": 0.5}}
        self.assertEqual(vectors.thresholds(self.db, cfg), {"floor": 0.25, "weak": 0.5, "source": {"floor": "index", "weak": "config"}})
        os.environ["VG_VECTOR_FLOOR"] = "0.3"
        self.assertEqual(vectors.thresholds(self.db, cfg), {"floor": 0.3, "weak": 0.5, "source": {"floor": "environment", "weak": "config"}})

    def test_vectors_status_reports_the_thresholds_in_effect(self):
        from specitout.vault.db import open_db
        v = Vault()
        try:
            v.vg("index", embedder=False)
            db = open_db(str(v.db))
            self.set_meta(db, "embed_model", "arctic")
            vectors.store_thresholds(db, "arctic", 0.25, 0.39)
            db.close()
            st = v.vg("vectors", "status", embedder=False)
            self.assertEqual(st["thresholds"], {"floor": 0.25, "weak": 0.39, "source": {"floor": "index", "weak": "index"}})
        finally:
            v.close()


class TestCoverage(unittest.TestCase):
    def test_r_vault_008_title_match_outranks_repeated_body_term(self):
        t = query_terms("netavark dns resolver")
        title_hit, _ = coverage(t, "netavark dns resolver", "", "", "", 120)
        body_hit, _ = coverage(t, "something else", "", "", "dns " * 200, 120)
        self.assertGreater(title_hit, body_hit)

    def test_shorter_note_wins_at_equal_coverage(self):
        t = query_terms("alpha beta")
        short, _ = coverage(t, "alpha beta", "", "", "", 100)
        long, _ = coverage(t, "alpha beta", "", "", "", 5000)
        self.assertGreater(short, long)

    def test_stopwords_dropped(self):
        self.assertEqual(query_terms("how do I fix the dns"), [("fix",), ("dns",)])


class TestWithoutEmbedder(unittest.TestCase):
    def setUp(self):
        self.v = Vault()

    def tearDown(self):
        self.v.close()

    def test_r_vault_027_everything_works_and_says_full_text(self):
        r = self.v.vg("index", embedder=False)
        self.assertEqual(r["indexed"], 3)
        self.assertFalse(r["vectors"]["available"])
        self.assertGreater(r["vectors"]["pending"], 0)        # chunks stored, waiting for catch-up
        c = self.v.vg("context", "aardvark resolver", embedder=False)
        self.assertEqual(c["retrieval"]["mode"], "full-text")
        self.assertEqual(c["matches"][0]["path"], "Memory/podman-dns.md")
        w = self.v.vg("capture", "Another note", "--body", "text", "--keywords", "x", embedder=False)
        self.assertEqual(w["status"], "created")
        self.assertIn("unchecked", w.get("similarity", ""))


@unittest.skipUnless(HAVE_EMBEDDER, "embedder not installed (SIO-Vault scripts/setup_embedder.sh)")
class TestWithEmbedder(unittest.TestCase):
    def setUp(self):
        self.v = Vault()

    def tearDown(self):
        self.v.close()

    def test_catch_up_after_writes_outside_the_client(self):
        r = self.v.vg("index", embedder=False)                 # indexed with no embedder
        self.assertGreater(r["vectors"]["pending"], 0)
        s = self.v.vg("vectors", "sync")                       # catch-up embeds the backlog
        self.assertEqual(s["vectors"]["pending"], 0)
        st = self.v.vg("vectors", "status")
        self.assertEqual(st["notes_with_vector"], 3)
        # Obsidian / another machine: one note created, one edited, one deleted.
        self.v.write("Memory/new.md", note("Garden tomatoes", ["food"], "## Watering\nWater tomatoes at the root."))
        self.v.write("Memory/vim.md", note("Vim editor keybindings", ["editor"],
                                           "## Modes\nNormal, insert and visual modes.\n\n## Saving\nUse :x to save and quit."))
        (self.v.vault / "Memory/sourdough.md").unlink()
        s = self.v.vg("vectors", "sync")
        self.assertEqual((s["indexed"], s["removed"]), (2, 1))
        self.assertEqual(s["vectors"]["embedded"], 2)          # the new note's chunk + vim's edited section only
        st = self.v.vg("vectors", "status")
        self.assertEqual((st["notes_with_vector"], st["chunks_pending"]), (3, 0))

    def test_weak_match_follows_the_index_calibration(self):
        from specitout.vault.db import get_meta, open_db
        self.v.vg("vectors", "sync")
        q = "container cannot look up hostnames"          # a paraphrase: no full-text match covers every term
        before = self.v.vg("context", q)
        self.assertFalse(before["retrieval"].get("weak_match"))
        sim = before["retrieval"]["best_similarity"]
        db = open_db(str(self.v.db))
        vectors.store_thresholds(db, get_meta(db, "embed_model"), 0.60, min(0.999, sim + 0.05))
        db.close()
        after = self.v.vg("context", q)
        self.assertTrue(after["retrieval"].get("weak_match"))
        self.assertEqual(self.v.vg("vectors", "status")["thresholds"]["source"]["weak"], "index")

    def test_r_vault_045_paraphrase_found_with_section(self):
        self.v.vg("vectors", "sync")
        c = self.v.vg("context", "container cannot look up hostnames")
        self.assertEqual(c["retrieval"]["mode"], "hybrid")
        top = c["matches"][0]
        self.assertEqual(top["path"], "Memory/podman-dns.md")
        self.assertIn(top.get("section"), ("Cause", "Fix", "Rootless containers could not resolve names"))

    def test_r_vault_046_near_copy_refused_unless_allowed(self):
        self.v.vg("vectors", "sync")
        t, k, b = NOTES["Memory/podman-dns.md"]
        r = self.v.vg("capture", t + " again", "--body", b, "--keywords", ",".join(k), "--type", "memory")
        self.assertIn("error", r)
        self.assertIn("Memory/podman-dns.md", r["error"])
        r = self.v.vg("capture", t + " again", "--body", b, "--keywords", ",".join(k), "--type", "memory",
                      "--allow-similar")
        self.assertEqual(r.get("status"), "created")

    def test_correction_is_not_a_near_copy_of_the_note_it_supersedes(self):
        # 2026-11-18: a correction restates the note it replaces; --supersedes excludes that note from the
        # near-copy refusal and marks it superseded.
        self.v.vg("vectors", "sync")
        t, k, b = NOTES["Memory/podman-dns.md"]
        r = self.v.vg("capture", t + " (corrected)", "--body", b, "--keywords", ",".join(k), "--type", "memory",
                      "--supersedes", "podman-dns")
        self.assertEqual(r.get("status"), "created", r)
        self.assertEqual(r["superseded"], ["Memory/podman-dns.md"])
        self.assertIn("status: superseded", (self.v.vault / "Memory/podman-dns.md").read_text())

    def test_unrelated_capture_passes_without_suggestions(self):
        self.v.vg("vectors", "sync")
        r = self.v.vg("capture", "Bluetooth pairing on Linux", "--body", "Use bluetoothctl to pair devices.",
                      "--keywords", "linux")
        self.assertEqual(r.get("status"), "created")
        self.assertFalse(r.get("similar"))

    def test_model_change_reembeds_everything(self):
        self.v.vg("vectors", "sync")
        import sqlite3
        con = sqlite3.connect(self.v.db)
        con.execute("UPDATE meta SET value = 'other-model' WHERE key = 'embed_model'")
        con.commit()
        con.close()
        s = self.v.vg("vectors", "sync")
        self.assertTrue(s["vectors"]["reembed_all"])
        self.assertEqual(s["vectors"]["pending"], 0)


class TestQueryTransactions(unittest.TestCase):
    """R-VAULT-041 on the log tables: queryId on every query, feedback with the agent's question."""

    def setUp(self):
        self.v = Vault()
        cfg = json.loads(self.v.cfg.read_text())
        cfg["logDb"] = str(self.v.dir / "log.sqlite")
        self.v.cfg.write_text(json.dumps(cfg))
        self.v.vg("index", embedder=False)

    def tearDown(self):
        self.v.close()

    def vg(self, *a):
        # Its own log file (cfg logDb) and a real actor: the suite-wide test isolation would hide these rows.
        env = {**{k: v for k, v in os.environ.items() if k != "VG_LOG_DB"}, "PYTHONPATH": str(PY_ROOT),
               "VG_CONFIG": str(self.v.cfg), "VG_LOG_ENABLED": "1", "SPECITOUT_ACTOR": "agent:test-fixture",
               "VG_EMBEDDER": "off", "VG_MONITOR_ENABLED": "0", "VG_LOG_DIR": str(self.v.dir / "logs")}
        r = subprocess.run([sys.executable, "-m", "specitout.vault", *a], capture_output=True, text=True, env=env)
        return json.loads(r.stdout)

    def test_feedback_round_trip_and_survives_index_rebuild(self):
        c = self.vg("context", "aardvark resolver")
        qid = c["queryId"]
        self.assertTrue(qid.startswith("q"))
        r = self.vg("feedback", qid, "--question", "why can containers not resolve names", "--useful", "Memory/podman-dns.md")
        self.assertEqual((r["useful"], r["relevant"]), (1, ["Memory/podman-dns.md"]))
        self.assertIn("error", self.vg("feedback", qid, "--useful", "Memory/podman-dns.md"))          # no question
        self.assertIn("error", self.vg("feedback", qid, "--question", "q", "--useful", "Memory/vim.md"))  # not returned
        self.assertIn("error", self.vg("feedback", "q-unknown", "--question", "q", "--none"))
        os.remove(self.v.db)                                   # the index is destroyed and rebuilt…
        self.v.vg("index", embedder=False)
        rec = self.vg("feedback", "recent")                    # …the transaction log is not
        self.assertEqual(rec["queries"][0]["feedback"]["question"], "why can containers not resolve names")
        st = self.vg("feedback", "stats", "--by", "command")
        self.assertEqual(st["with_feedback"], 1)


def _pg_store():
    """The Postgres store from ~/.claude/specitout.json (or VG_TEST_PG_CONFIG), if one answers."""
    from specitout.config import load_config
    path = os.environ.get("VG_TEST_PG_CONFIG")
    cfg = load_config({"config": path} if path else {})
    st = dict(cfg.get("store") or {})
    if st.get("kind") != "postgres":
        return None
    try:
        from specitout.vault.pgstore import PgDb
        db = PgDb({**st, "database": st.get("database", "vault")})
        db.pg.query("DROP DATABASE IF EXISTS vault_test")
        db.pg.query("CREATE DATABASE vault_test")
        db.close()
        return {**st, "database": "vault_test"}
    except Exception:
        return None


PG = _pg_store() if HAVE_EMBEDDER else None


@unittest.skipUnless(PG, "no Postgres store configured and reachable (store.kind postgres)")
class TestPostgresStore(unittest.TestCase):
    """The same behaviour on the Postgres + pgvector store, in a throwaway vault_test database."""

    def setUp(self):
        self.v = Vault()
        cfg = json.loads(self.v.cfg.read_text())
        cfg.pop("db")
        cfg["store"] = PG
        self.v.cfg.write_text(json.dumps(cfg))

    def tearDown(self):
        self.v.close()
        from specitout.vault.pgstore import PgDb
        db = PgDb(PG)
        for t in ("chunks", "note_vectors", "node_fts", "edges", "tags", "keywords", "issues", "nodes", "meta"):
            db.pg.query(f"TRUNCATE {t} CASCADE")
        db.close()

    def test_index_context_capture_and_catch_up(self):
        r = self.v.vg("vectors", "build")
        self.assertEqual((r["indexed"], r["vectors"]["pending"]), (3, 0))
        st = self.v.vg("vectors", "status")
        self.assertEqual((st["store"], st["notes_with_vector"]), ("postgres", 3))
        c = self.v.vg("context", "container cannot look up hostnames")
        self.assertEqual(c["retrieval"]["mode"], "hybrid")
        self.assertEqual(c["matches"][0]["path"], "Memory/podman-dns.md")
        c = self.v.vg("context", "aardvark", embedder=False)
        self.assertEqual(c["matches"][0]["path"], "Memory/podman-dns.md")   # full-text twin
        t, k, b = NOTES["Memory/podman-dns.md"]
        r = self.v.vg("capture", t + " again", "--body", b, "--keywords", ",".join(k), "--type", "memory")
        self.assertIn("Memory/podman-dns.md", r.get("error", ""))
        (self.v.vault / "Memory/sourdough.md").unlink()
        s = self.v.vg("vectors", "sync")
        self.assertEqual(s["removed"], 1)
        self.assertEqual(self.v.vg("vectors", "status")["notes_with_vector"], 2)


if __name__ == "__main__":
    unittest.main()
