"""Enrichment keys (SIO-Vault 0.13): `sio-vault enrich`, the key file, key chunks in the index, per-model levels.

A fake OpenAI-compatible server stands in for LM Studio, so no model is needed."""
from __future__ import annotations

import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

import _vgutil  # noqa: F401
from vaultfixture import VaultFixture, note
from specitout.vault import enrich as E
from specitout.vault import vectors
from specitout.vault.db import get_meta, open_db


class FakeLMStudio:
    """/v1/models, /api/v0/models (load state) and /v1/chat/completions with canned keys."""

    def __init__(self, models=("qwen/qwen3.8-27b",), loaded=("qwen/qwen3.8-27b",)):
        self.models, self.loaded, self.prompts = list(models), set(loaded), []
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, obj):
                body = json.dumps(obj).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                if self.path == "/v1/models":
                    self._send({"data": [{"id": m} for m in outer.models]})
                elif self.path == "/api/v0/models":
                    self._send({"data": [{"id": m, "state": "loaded" if m in outer.loaded else "not-loaded"}
                                         for m in outer.models]})
                else:
                    self.send_error(404)

            def do_POST(self):
                req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.prompts.append(req)
                user = req["messages"][1]["content"]
                title = next(l.split(": ", 1)[1] for l in user.splitlines() if l.startswith("Title: "))
                keys = {"summary": f"About {title}.", "questions": [f"how do I zorbify {title}?"],
                        "queries": ["zorbify quux"], "aliases": ["flimflam"]}
                self._send({"choices": [{"message": {"content": json.dumps(keys)}, "finish_reason": "stop"}],
                            "usage": {"prompt_tokens": 10, "completion_tokens": 5}})

        self.server = HTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1/chat/completions"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class TestEnrich(VaultFixture):
    FILES = {
        "Memory/netavark.md": note("Netavark DNS", "Containers resolve names through aardvark-dns.", type_="memory"),
        "Memory/swift.md": note("Swift actors", "Actor isolation in Swift 6.", type_="concept"),
        "DailyNotes/2026-11-28.md": note("2026-11-28", "- did things", type_="daily"),
        "SAP/secret.md": note("Employer note", "Never sent anywhere."),
    }
    CONFIG = {"readOnlyPrefixes": ["SAP/"]}

    def setUp(self):
        super().setUp()
        self.lm = FakeLMStudio()
        self.addCleanup(self.lm.close)
        self.cfg["enrichment"] = {"url": self.lm.url, "workers": 2}
        self.saved = {k: os.environ.pop(k, None) for k in ("VG_ENRICH", "VG_EMBEDDER")}
        os.environ["VG_EMBEDDER"] = "off"
        self.addCleanup(self._restore)
        self.lock = os.path.join(self.tmp, "enrich.lock")
        self._lock, E.LOCK = E.LOCK, self.lock
        self.addCleanup(setattr, E, "LOCK", self._lock)

    def _restore(self):
        for k, v in self.saved.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v

    def test_key_file_sits_beside_the_index_and_can_be_turned_off(self):
        self.assertEqual(vectors.keys_file(self.cfg), os.path.join(self.tmp, "graph-keys.jsonl"))
        self.assertIsNone(vectors.keys_file({**self.cfg, "enrichment": {"file": "off"}}))
        os.environ["VG_ENRICH"] = "off"
        self.assertIsNone(vectors.keys_file(self.cfg))

    def test_status_counts_only_notes_that_may_be_sent(self):
        st = E.status(self.db(), self.cfg)
        self.assertEqual((st["notes"], st["current"], st["missing"]), (2, 0, 2))   # no daily log, no SAP/

    def test_run_writes_keys_reindexes_and_they_are_searchable(self):
        r = E.run(self.cfg)
        self.assertEqual((r["generated"], r["errors"], r["model"]), (2, 0, "qwen/qwen3.8-27b"))
        sent = " ".join(p["messages"][1]["content"] for p in self.lm.prompts)
        self.assertNotIn("Never sent anywhere", sent)
        self.assertNotIn("did things", sent)
        with open(vectors.keys_file(self.cfg)) as fh:
            recs = [json.loads(l) for l in fh]
        self.assertEqual(sorted(r["path"] for r in recs), ["Memory/netavark.md", "Memory/swift.md"])
        db = open_db(self.cfg["db"], readonly=True, create=False)
        self.addCleanup(db.close)
        hit = db.all("SELECT path FROM node_fts WHERE node_fts MATCH 'zorbify'")
        self.assertEqual(len(hit), 2)                                  # keys are full-text terms now
        st = E.status(db, self.cfg)
        self.assertEqual((st["current"], st["missing"]), (2, 0))
        self.assertEqual(E.run(self.cfg)["generated"], 0)                # resumable: nothing left to do

    def test_a_changed_note_is_stale_and_regenerated(self):
        E.run(self.cfg)
        self.write("Memory/swift.md", note("Swift actors", "Actor isolation and Sendable in Swift 6.", type_="concept"))
        self.index()
        st = E.status(self.db(), self.cfg)
        self.assertEqual(st["stale"], 1)
        self.assertEqual(E.run(self.cfg)["generated"], 1)

    def test_whole_vault_index_with_keys_records_them_and_chunks_carry_them(self):
        E.run(self.cfg)
        self.index()
        db = open_db(self.cfg["db"], readonly=True, create=False)
        self.addCleanup(db.close)
        self.assertEqual(get_meta(db, vectors.KEYS_META), vectors.keys_file(self.cfg))
        keyed = db.all("SELECT path FROM chunks WHERE heading = ?", vectors.KEY_HEADING)
        self.assertEqual({r["path"] for r in keyed}, {"Memory/netavark.md", "Memory/swift.md"})

    def test_auto_uses_only_a_loaded_model(self):
        self.lm.loaded = set()
        with self.assertRaises(E.EnrichError):
            E.run(self.cfg, auto=True)
        self.assertEqual(self.lm.prompts, [])
        self.lm.models.append("google/gemma-4-31b-qat")
        self.lm.loaded = {"google/gemma-4-31b-qat"}
        self.assertEqual(E.run(self.cfg, auto=True)["model"], "google/gemma-4-31b-qat")

    def test_auto_through_the_cli_is_quiet_when_nothing_is_loaded(self):
        self.lm.loaded = set()
        with open(self.config_path) as fh:
            c = json.load(fh)
        c["enrichment"] = {"url": self.lm.url}
        with open(self.config_path, "w") as fh:
            json.dump(c, fh)
        out, _ = self.vg("enrich", "--auto", "--quiet", env={"VG_EMBEDDER": "off"})
        self.assertIn("skipped", out)

    def test_a_remote_server_is_refused(self):
        self.cfg["enrichment"] = {"url": "http://192.0.2.1:1234/v1/chat/completions"}
        with self.assertRaises(E.EnrichError) as ctx:
            E.run(self.cfg)
        self.assertIn("private", str(ctx.exception))

    def test_another_run_in_progress_is_refused(self):
        open(self.lock, "w").close()
        with self.assertRaises(E.EnrichError):
            E.run(self.cfg)


class TestModelProfiles(unittest.TestCase):
    def setUp(self):
        import shutil
        import tempfile
        from specitout.vault.db import set_meta
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.db = open_db(os.path.join(self.dir, "i.sqlite"), create=True)
        self.addCleanup(self.db.close)
        self.set_meta = set_meta
        self.saved = {k: os.environ.pop(k) for k in ("VG_VECTOR_FLOOR", "VG_WEAK_AT", "VG_QUERY_PREFIX") if k in os.environ}
        self.addCleanup(os.environ.update, self.saved)

    def test_arctic_levels_with_and_without_key_chunks(self):
        self.set_meta(self.db, "embed_model", "snowflake-arctic-embed-m-v1.5")
        t = vectors.thresholds(self.db)
        self.assertEqual((t["floor"], t["weak"]), (0.245, 0.367))
        self.set_meta(self.db, vectors.KEYS_META, "/x/graph-keys.jsonl")
        t = vectors.thresholds(self.db)
        self.assertEqual((t["floor"], t["weak"], t["source"]["weak"]), (0.256, 0.397, "default"))

    def test_bge_small_keeps_its_levels(self):
        self.set_meta(self.db, "embed_model", "bge-small-en-v1.5")
        self.set_meta(self.db, vectors.KEYS_META, "/x/graph-keys.jsonl")
        t = vectors.thresholds(self.db)
        self.assertEqual((t["floor"], t["weak"]), (0.60, 0.70))

    def test_query_prefix_follows_the_model(self):
        self.assertTrue(vectors.query_prefix({}, "snowflake-arctic-embed-m-v1.5").startswith("Represent"))
        self.assertEqual(vectors.query_prefix({}, "bge-small-en-v1.5"), "")
        self.assertEqual(vectors.query_prefix({"embedder": {"queryPrefix": "q: "}}, "snowflake-arctic-embed-m-v1.5"), "q: ")

    def test_default_model_falls_back_to_the_installed_one(self):
        import tempfile
        home = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, home, ignore_errors=True)
        old = os.environ.get("HOME")
        os.environ["HOME"] = home
        self.addCleanup(lambda: os.environ.__setitem__("HOME", old) if old else None)
        os.makedirs(os.path.join(home, ".specitout", "models", "bge-small-en-v1.5"))
        open(os.path.join(home, ".specitout", "models", "bge-small-en-v1.5", "model.safetensors"), "w").close()
        self.assertTrue(vectors.embedder_config({})["model"].endswith("bge-small-en-v1.5"))
        os.makedirs(os.path.join(home, ".specitout", "models", "snowflake-arctic-embed-m-v1.5"))
        open(os.path.join(home, ".specitout", "models", "snowflake-arctic-embed-m-v1.5", "model.safetensors"), "w").close()
        self.assertTrue(vectors.embedder_config({})["model"].endswith("snowflake-arctic-embed-m-v1.5"))

    def test_key_chunks_are_left_out_of_the_note_vector(self):
        vectors.ensure_schema(self.db)
        a, b = vectors.pack([1.0, 0.0]), vectors.pack([0.0, 1.0])
        self.db.run("INSERT INTO chunks (path, idx, heading, hash, vec) VALUES ('n.md', 0, '', 'h0', ?)", a)
        self.db.run("INSERT INTO chunks (path, idx, heading, hash, vec) VALUES ('n.md', 1, ?, 'h1', ?)",
                    vectors.KEY_HEADING, b)
        vectors._note_vector(self.db, "n.md")
        v = vectors.unpack(self.db.get("SELECT vec FROM note_vectors WHERE path = 'n.md'")["vec"])
        self.assertAlmostEqual(v[0], 1.0, places=5)
        self.assertAlmostEqual(v[1], 0.0, places=5)


if __name__ == "__main__":
    unittest.main()
