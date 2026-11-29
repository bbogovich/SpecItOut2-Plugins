"""sio-ref: EPUB/PDF table-of-contents reading, the index build, and catalog/toc/search/read."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from specitout.ref import library as L          # noqa: E402
from specitout.ref.epub import read_epub        # noqa: E402
from specitout.ref.pdf import entries_from      # noqa: E402

CONTAINER = """<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>"""
OPF = """<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="2.0">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Queues in Practice</dc:title><dc:creator>A. Writer</dc:creator></metadata>
<manifest><item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>
<item id="c1" href="ch1.html" media-type="application/xhtml+xml"/><item id="c2" href="ch2.html" media-type="application/xhtml+xml"/></manifest>
<spine toc="ncx"><itemref idref="c1"/><itemref idref="c2"/></spine></package>"""
NCX = """<?xml version="1.0"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/"><navMap>
<navPoint id="n1"><navLabel><text>1. Backpressure</text></navLabel><content src="ch1.html"/>
  <navPoint id="n2"><navLabel><text>Bounded Buffers</text></navLabel><content src="ch1.html#bounded"/></navPoint>
  <navPoint id="n3"><navLabel><text>Load Shedding</text></navLabel><content src="ch1.html#shed"/></navPoint>
</navPoint>
<navPoint id="n4"><navLabel><text>2. Retries</text></navLabel><content src="ch2.html"/></navPoint>
</navMap></ncx>"""
CH1 = """<html><head><title>x</title><style>p{}</style></head><body><h1>1. Backpressure</h1>
<p>Producers outpace consumers.</p><h2 id="bounded">Bounded Buffers</h2><p>A bounded buffer blocks the producer
when full.</p><h2 id="shed">Load Shedding</h2><p>Drop requests at the edge when the queue is deep.</p></body></html>"""
CH2 = """<html><body><h1>2. Retries</h1><p>Exponential backoff with jitter avoids thundering herds.</p>
<pre>delay = base * 2 ** attempt</pre></body></html>"""


def make_epub(path, title_suffix=""):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", CONTAINER)
        z.writestr("OEBPS/content.opf", OPF.replace("Queues in Practice", "Queues in Practice" + title_suffix))
        z.writestr("OEBPS/toc.ncx", NCX)
        z.writestr("OEBPS/ch1.html", CH1)
        z.writestr("OEBPS/ch2.html", CH2)


class TestEpub(unittest.TestCase):
    def test_entries_map_to_their_own_text(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "q.epub")
            make_epub(p)
            r = read_epub(p)
        self.assertEqual((r["title"], r["author"]), ("Queues in Practice", "A. Writer"))
        e = {x["title"]: x for x in r["entries"]}
        self.assertEqual([x["depth"] for x in r["entries"]], [0, 1, 1, 0])
        self.assertIn("Producers outpace", e["1. Backpressure"]["text"])
        self.assertNotIn("bounded buffer blocks", e["1. Backpressure"]["text"])
        self.assertIn("blocks the producer", e["Bounded Buffers"]["text"])
        self.assertNotIn("Drop requests", e["Bounded Buffers"]["text"])
        self.assertIn("Drop requests", e["Load Shedding"]["text"])
        self.assertIn("jitter", e["2. Retries"]["text"])
        self.assertIn("delay = base * 2 ** attempt", e["2. Retries"]["text"])
        self.assertNotIn("p{}", e["1. Backpressure"]["text"])          # style text skipped

    def test_encrypted_epub_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "q.epub")
            make_epub(p)
            with zipfile.ZipFile(p, "a") as z:
                z.writestr("META-INF/encryption.xml", "<encryption/>")
            with self.assertRaises(ValueError):
                read_epub(p)


class TestPdfEntries(unittest.TestCase):
    def test_outline_page_ranges(self):
        data = {"text": ["cover", "intro text", "chapter one", "more one", "chapter two"],
                "outline": [{"title": "Intro", "depth": 0, "page": 1}, {"title": "One", "depth": 0, "page": 2},
                            {"title": "One.1", "depth": 1, "page": 2}, {"title": "Two", "depth": 0, "page": 4}]}
        r = entries_from(data)
        e = [(x["title"], x["page"], x["text"]) for x in r["entries"]]
        self.assertEqual(e[0], ("Front matter", 1, "cover"))
        self.assertEqual(e[1], ("Intro", 2, "intro text"))
        self.assertEqual(e[2], ("One", 3, ""))                         # shares its page with One.1
        self.assertEqual(e[3], ("One.1", 3, "chapter one\nmore one"))
        self.assertEqual(e[4], ("Two", 5, "chapter two"))

    def test_no_outline_uses_page_windows(self):
        r = entries_from({"text": [f"page {i}" for i in range(20)], "outline": []})
        self.assertEqual([x["title"] for x in r["entries"]], ["Pages 1-8", "Pages 9-16", "Pages 17-20"])
        self.assertFalse(r["outline"])

    def test_no_text_layer_is_an_error(self):
        with self.assertRaises(RuntimeError):
            entries_from({"text": ["", " "], "outline": []})


class TestLibrary(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "Books")
        for sub in ("Architecture", "Fiction"):
            os.makedirs(os.path.join(self.root, sub))
        make_epub(os.path.join(self.root, "Architecture", "queues.epub"))
        with open(os.path.join(self.root, "Architecture", "queues.pdf"), "wb") as f:
            f.write(b"%PDF-1.4 not used")
        make_epub(os.path.join(self.root, "Fiction", "novel.epub"), " (fiction)")
        cfg = os.path.join(self.tmp.name, "specitout.json")      # `ref` settings come from the configuration
        with open(cfg, "w") as f:
            json.dump({"ref": {"exclude": ["Fiction"]}}, f)
        self.saved_cfg = os.environ.get("VG_CONFIG")
        os.environ["VG_CONFIG"] = cfg
        self.db = L.open_db(os.path.join(self.tmp.name, "ref.sqlite"))
        self.res = L.build(self.db, self.root)

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()
        if self.saved_cfg is None:
            os.environ.pop("VG_CONFIG", None)
        else:
            os.environ["VG_CONFIG"] = self.saved_cfg

    def test_build_without_a_library_folder_says_where_to_set_it(self):
        with open(os.environ["VG_CONFIG"], "w") as f:
            json.dump({}, f)
        db = L.open_db(os.path.join(self.tmp.name, "empty.sqlite"))
        try:
            self.assertIn("ref.root", L.build(db)["error"])
        finally:
            db.close()

    def test_build_prefers_epub_and_skips_excluded_folders(self):
        self.assertEqual((self.res["titles"], self.res["indexed"], self.res["failed"]), (1, 1, []))
        b = L.catalog(self.db)["books"]
        self.assertEqual([(x["key"], x["format"], x["category"]) for x in b], [("queues", "epub", "Architecture")])
        self.assertEqual(self.db.execute("SELECT other_formats FROM books").fetchone()[0], "pdf")

    def test_unchanged_books_are_skipped_and_touched_ones_rebuilt(self):
        self.assertEqual(L.build(self.db, self.root)["unchanged"], 1)
        p = os.path.join(self.root, "Architecture", "queues.epub")
        os.utime(p, (time.time() + 10, time.time() + 10))
        r = L.build(self.db, self.root)
        self.assertEqual((r["indexed"], r["unchanged"]), (1, 0))
        self.assertEqual(self.db.execute("SELECT count(*) FROM section_fts").fetchone()[0], 4)   # no duplicates

    def test_toc_search_read(self):
        t = L.toc(self.db, "queues", depth=0)
        self.assertEqual([e["title"] for e in t["entries"]], ["1. Backpressure", "2. Retries"])
        self.assertEqual(len(L.toc(self.db, "Queues in", depth=1)["entries"]), 4)   # title lookup
        s = L.search(self.db, "load shedding queue")
        self.assertEqual(s["match_mode"], "all terms")
        self.assertEqual(s["results"][0]["id"], "queues/2")
        self.assertEqual(s["results"][0]["section"], "1. Backpressure > Load Shedding")
        none = L.search(self.db, "jitter zeppelin")      # no all-terms match: nothing, and a hint
        self.assertEqual((none["match_mode"], none["count"]), ("none", 0))
        self.assertIn("catalog", none["hint"])
        self.assertEqual(L.search(self.db, "jitter zeppelin", loose=True)["match_mode"], "any term")
        os.environ["SIO_REF_RANK"] = "v2"
        try:
            self.assertEqual(L.search(self.db, "jitter zeppelin")["match_mode"], "none")      # no one-term fallback
            self.assertEqual(L.search(self.db, "jitter backoff zeppelin")["match_mode"], "two or more terms")
        finally:
            del os.environ["SIO_REF_RANK"]
        r = L.read(self.db, "queues/0", children=True)
        self.assertIn("## Bounded Buffers", r["text"])
        self.assertTrue(r["text"].startswith("[REF-START queues/0]"))
        self.assertIn("error", L.read(self.db, "queues/99"))

    def test_duplicate_titles_and_book_prior(self):
        os.environ["SIO_REF_RANK"] = "v2"
        self.addCleanup(os.environ.pop, "SIO_REF_RANK", None)
        os.makedirs(os.path.join(self.root, "Copies"))
        make_epub(os.path.join(self.root, "Copies", "queues-copy.epub"))
        L.build(self.db, self.root)
        s = L.search(self.db, "bounded buffer producer")
        self.assertEqual(len({r["id"].split("/")[0] for r in s["results"]}), 1)     # one copy only
        prior = L._book_prior(self.db, "queues retries")
        self.assertTrue(prior and max(prior.values()) == 1.0)                    # title + chapter title

    def test_read_pages_long_sections(self):
        r = L.read(self.db, "queues/0", children=True, max_tokens=10)
        self.assertEqual(r["next_offset"], 40)
        r2 = L.read(self.db, "queues/0", children=True, max_tokens=10, offset=r["next_offset"])
        self.assertNotEqual(r["text"], r2["text"])

    def test_removed_books_leave_the_index(self):
        os.remove(os.path.join(self.root, "Architecture", "queues.epub"))
        os.remove(os.path.join(self.root, "Architecture", "queues.pdf"))
        self.assertEqual(L.build(self.db, self.root)["removed"], 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM sections").fetchone()[0], 0)

    def test_summaries_round_trip(self):
        out = os.path.join(self.tmp.name, "work.jsonl")
        n = L.export_work(self.db, out, min_tokens=1)["sections"]
        self.assertEqual(n, 4)
        with open(out) as f:
            first = json.loads(f.readline())
        summ = os.path.join(self.tmp.name, "s.jsonl")
        with open(summ, "w") as f:
            f.write(json.dumps({"id": first["id"], "summary": "Why producers must slow down."}) + "\nnot json\n")
        self.assertEqual(L.import_summaries(self.db, summ), {"imported": 1, "skipped": 1})
        self.assertEqual(L.toc(self.db, "queues", depth=0)["entries"][0]["summary"], "Why producers must slow down.")


if __name__ == "__main__":
    unittest.main()
