"""Query scope: hubs skipped by default, config exclusions, the relates-to cap, the
capture-time relates-to rule, and the curator report built from the query log."""

import json
import os
import shutil
import tempfile
import unittest

import _vgutil  # noqa: F401  (sys.path)
from specitout.config import load_config
from specitout.vault.capture import CaptureError, capture_note
from specitout.vault.curation import curation_report
from specitout.vault.db import open_db
from specitout.vault.indexer import index_vault
from specitout.vault.query import context, neighborhood, route, search
from specitout.vault.semantics import is_hub
from specitout.vault.telemetry import query_event


def note(title, body, links=(), tags=(), extra=""):
    fm = [f"title: {title}"]
    if tags:
        fm.append(f"tags: [{', '.join(tags)}]")
    if links:
        fm.append("links:")
        for target, rel, weight in links:
            fm += [f"  - target: {target}", f"    rel: {rel}", f"    weight: {weight}"]
    return "---\n" + "\n".join(fm) + extra + "\n---\n\n" + body + "\n"


class ScopeFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        vault = os.path.join(cls.tmp, "vault")
        files = {
            "Topic/topic-index.md": note("Topic", "Map of the topic.",
                                         [("alpha", "has-part", 1), ("beta", "has-part", 1)]),
            "Topic/alpha.md": note("Alpha widget", "The alpha widget design.",
                                   [("topic-index", "part-of", 1), ("delta", "relates-to", 0.9)],
                                   extra="\nkeywords: [widgets]"),
            "DailyNotes/2026-09-22.md": note("2026-09-22", "Worked on the alpha widget.", [("alpha", "relates-to", 0.3)]),
            "Topic/beta.md": note("Beta gadget", "Unrelated beta gadget.", [("topic-index", "part-of", 1)]),
            "Topic/delta.md": note("Delta", "Delta notes."),
            "Maps/overview.md": note("Overview", "Everything: alpha widget and more.", tags=["moc"]),
            "SAP/secret.md": note("Alpha widget internal", "Employer alpha widget."),
            "Private/p.md": note("Alpha widget private", "Private alpha widget.", tags=["private"]),
        }
        for rel, text in files.items():
            path = os.path.join(vault, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as fh:
                fh.write(text)
        conf = os.path.join(cls.tmp, "cfg.json")
        with open(conf, "w") as fh:
            json.dump({"logs": {"enabled": False, "dir": os.path.join(cls.tmp, "logs")},
                       "monitor": {"enabled": False}, "readOnlyPrefixes": ["SAP/"],
                       "exclude": {"folders": ["SAP"], "tags": ["#Private"]}}, fh)
        cls.cfg = load_config({"vault": vault, "db": os.path.join(cls.tmp, "g.sqlite"), "config": conf})
        index_vault(cls.cfg, full=True)
        cls.opts = {"exclude": cls.cfg["exclude"]}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def q(self, fn, *args):
        db = open_db(self.cfg["db"], readonly=True, create=False)
        try:
            return fn(db, *args)
        finally:
            db.close()


class HubRuleTests(unittest.TestCase):
    def test_labels(self):
        self.assertTrue(is_hub("Areas/Languages/lang-swift.md", None, ["moc"]))
        self.assertTrue(is_hub("a/b.md", "index", []))
        self.assertTrue(is_hub("Projects/X/sio-index.md"))
        self.assertTrue(is_hub("Resources/Security/security-moc.md"))
        self.assertTrue(is_hub("index.md"))
        # Content notes whose names merely contain the word are not hubs.
        for path in ("Areas/Web/web-indexeddb.md", "Resources/Databases/database-indexing.md",
                     "SAP/x/ibp-hotsheets-mem-pv-index-dimension-axes.md"):
            self.assertFalse(is_hub(path, None, ["book-index"]), path)


class ScopeTests(ScopeFixture):
    def test_config_normalises_exclusions(self):
        self.assertEqual(self.cfg["exclude"], {"folders": ["SAP/"], "tags": ["private"]})

    def test_search_skips_hubs_and_exclusions(self):
        paths = [r["path"] for r in self.q(search, "alpha widget", self.opts)["results"]]
        self.assertIn("Topic/alpha.md", paths)
        for gone in ("Maps/overview.md", "SAP/secret.md", "Private/p.md"):
            self.assertNotIn(gone, paths)

    def test_overrides(self):
        paths = [r["path"] for r in self.q(search, "alpha widget", {**self.opts, "includeHubs": True,
                                                                    "includeExcluded": True})["results"]]
        paths += [r["path"] for r in self.q(search, "widget", {**self.opts, "includeHubs": True,
                                                              "includeExcluded": True, "limit": 10})["results"]]
        for back in ("Maps/overview.md", "SAP/secret.md", "Private/p.md"):
            self.assertIn(back, paths)
        # Asking for hubs by name implies them.
        tagged = self.q(search, "alpha", {**self.opts, "tag": "moc"})["results"]
        self.assertEqual([r["path"] for r in tagged], ["Maps/overview.md"])

    def test_expansion_does_not_cross_a_hub(self):
        out = self.q(context, "alpha widget", self.opts)
        nodes = {n["path"] for n in out["graph"]["nodes"]}
        self.assertNotIn("Topic/beta.md", nodes)          # sibling only reachable via the hub
        self.assertNotIn("Topic/topic-index.md", nodes)
        self.assertIn("Topic/topic-index.md", out["hubs_skipped"])
        wide = self.q(context, "alpha widget", {**self.opts, "includeHubs": True, "depth": 2})
        self.assertIn("Topic/beta.md", {n["path"] for n in wide["graph"]["nodes"]})
        self.assertNotIn("hubs_skipped", wide)

    def test_hub_seed_still_lists_its_children(self):
        out = self.q(neighborhood, ["Topic/topic-index.md"], {**self.opts, "depth": 1})
        self.assertEqual({n["path"] for n in out["nodes"]},
                         {"Topic/topic-index.md", "Topic/alpha.md", "Topic/beta.md"})

    def test_relates_to_capped_at_read_time(self):
        out = self.q(neighborhood, ["Topic/alpha.md"], {**self.opts, "depth": 1, "hopDecay": 1})
        delta = next(n for n in out["nodes"] if n["path"] == "Topic/delta.md")
        self.assertEqual(delta["relevance"], 0.5)          # hopDecay 1 isolates the cap
        edge = next(e for e in out["edges"] if e["dst"] == "Topic/delta.md")
        self.assertEqual(edge["weight"], 0.9)             # stored weight is reported unchanged


class TuningTests(ScopeFixture):
    def test_best_bm25_match_scores_highest(self):
        res = self.q(search, "widget", {**self.opts, "limit": 5})["results"]
        self.assertEqual(res[0]["path"], "Topic/alpha.md")   # title + body beat body-only
        self.assertTrue(all(0 < r["score"] <= 1.35 for r in res))

    def test_keyword_scopes_inside_fts_and_expansion(self):
        out = self.q(context, "alpha widget", {**self.opts, "keyword": "widgets", "includeHubs": True})
        self.assertEqual([m["path"] for m in out["matches"]], ["Topic/alpha.md"])
        self.assertEqual({n["path"] for n in out["graph"]["nodes"]}, {"Topic/alpha.md"})

    def test_any_term_fallback_decided_after_scope(self):
        # "alpha zebra": no note has both terms, so the any-term pass must run and find alpha.
        out = self.q(search, "alpha zebra", {**self.opts, "keyword": "widgets"})
        self.assertEqual(out["match_mode"], "any term")
        self.assertEqual([r["path"] for r in out["results"]], ["Topic/alpha.md"])

    def test_daily_notes_skipped_unless_asked(self):
        self.assertNotIn("DailyNotes/2026-09-22.md",
                         [r["path"] for r in self.q(search, "alpha widget", {**self.opts, "limit": 10})["results"]])
        self.assertIn("DailyNotes/2026-09-22.md",
                      [r["path"] for r in self.q(search, "alpha widget", {**self.opts, "includeDaily": True,
                                                                   "limit": 10})["results"]])

    def test_hop_decay_orders_by_distance(self):
        out = self.q(neighborhood, ["Topic/topic-index.md"], {**self.opts, "depth": 2, "includeHubs": True})
        rel = {n["path"]: n["relevance"] for n in out["nodes"]}
        self.assertGreater(rel["Topic/alpha.md"], rel["Topic/delta.md"])


class IterationAndRouteTests(ScopeFixture):
    def test_skip_walks_through_but_does_not_return(self):
        out = self.q(neighborhood, ["Topic/alpha.md"], {**self.opts, "depth": 2, "includeHubs": True,
                                                        "skip": "Topic/alpha.md,Topic/topic-index.md"})
        paths = {n["path"] for n in out["nodes"]}
        self.assertIn("Topic/beta.md", paths)        # reached THROUGH the skipped hub
        self.assertNotIn("Topic/alpha.md", paths)
        self.assertNotIn("Topic/topic-index.md", paths)

    def test_context_defaults_are_lean(self):
        out = self.q(context, "alpha widget", {**self.opts, "includeHubs": True})
        self.assertTrue(all(n["depth"] <= 1 for n in out["graph"]["nodes"]))

    def test_route_connects_two_queries(self):
        out = self.q(route, "alpha widget", "delta notes", {**self.opts, "minStrength": 0.01})
        self.assertEqual(out["routes"][0]["path"], ["Topic/alpha.md", "Topic/delta.md"])
        self.assertEqual(out["routes"][0]["rels"], ["relates-to"])
        self.assertEqual(out["routes"][0]["strength"], 0.3)      # min(0.9, 0.5 cap) x 0.6 decay

    def test_route_never_goes_through_a_hub_and_prunes_weak_paths(self):
        # alpha -> topic-index -> beta is the only connection, and topic-index is a hub.
        self.assertEqual(self.q(route, "alpha widget", "beta gadget", {**self.opts, "minStrength": 0.01})["routes"], [])
        self.assertEqual(self.q(route, "alpha widget", "delta notes", {**self.opts, "minStrength": 0.5})["routes"], [])


class ServeParityTests(ScopeFixture):
    def test_served_queries_keep_cli_scoping(self):
        from specitout.vault import server
        scoped = server._route(self.cfg, "GET", "/search", "q=alpha+widget&keyword=widgets", {})
        self.assertEqual([r["path"] for r in scoped["results"]], ["Topic/alpha.md"])
        daily = server._route(self.cfg, "GET", "/search", "q=alpha+widget&include_daily=true&limit=10", {})
        self.assertIn("DailyNotes/2026-09-22.md", [r["path"] for r in daily["results"]])
        routed = server._route(self.cfg, "GET", "/route", "from=alpha+widget&to=delta+notes", {})
        self.assertEqual(routed["routes"][0]["path"], ["Topic/alpha.md", "Topic/delta.md"])


class CaptureRuleTests(ScopeFixture):
    def capture(self, link, title, keywords=("arctic",)):
        # each stub its own body: identical one-word stubs are near-copies of each other (arctic: 0.966)
        return capture_note(self.cfg, {"title": title, "type": "derived", "body": f"Notes about {title}.",
                                       "links": [link], "backlink": False, "allowSimilar": True,
                                       "keywords": list(keywords)})

    def test_strong_relates_to_refused(self):
        with self.assertRaises(CaptureError) as err:
            self.capture({"target": "alpha", "rel": "relates-to", "weight": 0.8}, "One")
        self.assertIn("name the relation", str(err.exception))
        with self.assertRaises(CaptureError) as err:
            self.capture({"target": "alpha", "rel": "invented-rel", "weight": 0.8}, "Two")
        self.assertIn("not in the vocabulary", str(err.exception))

    def test_missing_keywords_is_refused(self):
        with self.assertRaises(CaptureError) as err:
            self.capture({"target": "alpha", "rel": "explains", "weight": 0.9}, "Five", keywords=())
        self.assertIn("No keywords", str(err.exception))

    def test_allowed(self):
        self.assertEqual(self.capture({"target": "alpha", "rel": "relates-to", "weight": 0.5}, "Three")["status"],
                         "created")
        self.assertEqual(self.capture({"target": "alpha", "rel": "explains", "weight": 0.9}, "Four")["status"],
                         "created")


class CurationTests(ScopeFixture):
    def test_report_from_log(self):
        log_dir = os.path.join(self.tmp, "logs")
        os.makedirs(log_dir, exist_ok=True)
        from specitout.vault.jscompat import local_date
        results = [{"path": "Topic/alpha.md", "depth": 0},
                   {"path": "Topic/delta.md", "depth": 1, "via": "Topic/alpha.md --relates-to-->"}]
        results += [{"path": f"Topic/n{i}.md", "depth": 1, "via": "Topic/delta.md --has-part-->"} for i in range(4)]
        events = [query_event("context", {}, "q1", results, 1, ["Topic/topic-index.md"]),
                  query_event("context", {}, "q2", results, 1),
                  query_event("context", {}, "nothing", [], 1)]
        with open(os.path.join(log_dir, f"vault-{local_date()}.jsonl"), "w") as fh:
            fh.write("not json\n")
            for e in events:
                fh.write(json.dumps(e) + "\n")
        self.assertEqual(events[0]["results"][1]["viaRel"], "relates-to")
        report = curation_report({**self.cfg, "logs": {"dir": log_dir}})
        self.assertEqual(report["queries"], 3)
        self.assertEqual(report["zero_result_queries"], 1)
        self.assertEqual(report["retype_candidates"][0],
                         {"notes": ["Topic/alpha.md", "Topic/delta.md"], "traversals": 2, "queries": 2,
                          "example_queries": ["q1", "q2"]})
        self.assertEqual(report["hub_candidates"][0]["path"], "Topic/delta.md")
        self.assertEqual(report["hubs_skipped"], [{"path": "Topic/topic-index.md", "queries": 1,
                                                   "example_queries": ["q1"]}])


if __name__ == "__main__":
    unittest.main()
