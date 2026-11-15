"""Keyword scoping — narrowing, not boosting."""

import unittest

import _vgutil  # noqa: F401  (sys.path)
from specitout.vault.frontmatter import extract_keywords
from specitout.vault.jscompat import dumps
from specitout.vault.query import normalise_keywords
from vaultfixture import VaultFixture, note


class ExtractKeywordsTests(unittest.TestCase):
    def test_forms(self):
        self.assertEqual(dumps(extract_keywords({"keywords": ["Swift", "macOS"]})), '["swift","macos"]')
        self.assertEqual(dumps(extract_keywords({"keywords": "Swift"})), '["swift"]')
        self.assertEqual(extract_keywords({}), [])
        self.assertEqual(extract_keywords(), [])
        self.assertEqual(extract_keywords({"keywords": ["SWIFT"]})[0], "swift")
        self.assertEqual(len(extract_keywords({"keywords": ["a", "A", " a "]})), 1)
        self.assertEqual(dumps(extract_keywords({"keywords": ["ok", None, {}, 42]})), '["ok","42"]')


class NormaliseKeywordsTests(unittest.TestCase):
    def test_cli_forms(self):
        self.assertEqual(normalise_keywords("a,b"), ["a", "b"])
        self.assertEqual(normalise_keywords(["a", "b"]), ["a", "b"])
        self.assertEqual(normalise_keywords(["a,b", "c"]), ["a", "b", "c"])
        self.assertEqual(normalise_keywords(" a , b "), ["a", "b"])
        self.assertEqual(normalise_keywords(None), [])
        self.assertEqual(normalise_keywords(""), [])
        self.assertEqual(normalise_keywords("SwiFT"), ["swift"])


class UnknownKeywordTests(VaultFixture):
    """R-VAULT-006 (spec 1.23.0): an unknown keyword is an error naming the nearest ones,
    still logged; a known keyword matching nothing is `count: 0` with a hint at `vg keywords`."""

    FILES = {
        "Areas/telemetry.md": note("Telemetry publisher", "The telemetry publisher never blocks.",
                                   keywords=["vault", "telemetry"],
                                   links=[("Areas/graph.md", "depends-on", 0.8)]),
        "Areas/graph.md": note("Graph traversal", "Weighted graph traversal decays relevance.",
                               keywords=["vault"]),
        "Areas/script.md": note("Screenplay format", "Screenplay pages and scenes.",
                                keywords=["scriptitout"]),
    }

    def assert_unknown(self, data, proc, keyword, nearest_contains):
        self.assertEqual(proc.returncode, 2, proc.stdout)
        self.assertEqual(data["error"], f"unknown keyword '{keyword}'")
        self.assertTrue(data["nearest"], "nearest is never empty while the index has keywords")
        self.assertLessEqual(len(data["nearest"]), 5)
        self.assertIn(nearest_contains, data["nearest"])

    def test_context_unknown_keyword_is_an_error(self):
        data, proc = self.vg("context", "telemetry", "--keyword", "telemetri", expect_ok=False)
        self.assert_unknown(data, proc, "telemetri", "telemetry")

    def test_search_unknown_keyword_is_an_error(self):
        data, proc = self.vg("search", "telemetry", "--keyword", "vault,nosuchkeyword", expect_ok=False)
        self.assert_unknown(data, proc, "nosuchkeyword", "vault")

    def test_neighborhood_unknown_keyword_is_an_error(self):
        data, proc = self.vg("neighborhood", "Areas/telemetry.md", "--keyword", "vaul", expect_ok=False)
        self.assert_unknown(data, proc, "vaul", "vault")

    def test_route_end_and_via_keywords_are_checked(self):
        data, proc = self.vg("route", "telemetry", "screenplay", "--from-keyword", "scriptitot",
                             expect_ok=False)
        self.assert_unknown(data, proc, "scriptitot", "scriptitout")
        data, proc = self.vg("route", "telemetry", "screenplay", "--to-keyword", "zzz", expect_ok=False)
        self.assertEqual(data["error"], "unknown keyword 'zzz'")
        data, proc = self.vg("route", "telemetry", "screenplay", "--via-keyword", "valt", expect_ok=False)
        self.assert_unknown(data, proc, "valt", "vault")

    def test_known_keyword_with_no_match_hints_at_keywords(self):
        data, _ = self.vg("search", "telemetry", "--keyword", "scriptitout")
        self.assertEqual(data["count"], 0)
        self.assertIn("vg keywords", data["hint"])
        data, _ = self.vg("context", "telemetry", "--keyword", "scriptitout")
        self.assertEqual(data["nodes"], [])
        self.assertIn("vg keywords", data["hint"])

    def test_unknown_keyword_still_writes_a_query_event(self):
        self.vg("context", "telemetry", "--keyword", "nosuchkeyword", expect_ok=False, env=self.log_env)
        events = self.log_events("query")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["resultCount"], 0)
        self.assertIn("keyword=nosuchkeyword", events[0]["queryString"])

    def test_query_string_carries_the_scope(self):
        self.vg("search", "telemetry", "--keyword", "Vault", env=self.log_env)
        self.vg("neighborhood", "Areas/telemetry.md", "--keyword", "vault", env=self.log_env)
        self.vg("context", "telemetry", env=self.log_env)
        qs = [e["queryString"] for e in self.log_events("query")]
        self.assertTrue(qs[0].endswith("; keyword=vault"), qs[0])
        self.assertTrue(qs[1].endswith("; keyword=vault"), qs[1])
        self.assertNotIn("keyword=", qs[2])

    def test_only_the_unknown_keyword_refusal_is_logged_among_errors(self):
        from specitout.vault.telemetry import should_log_query
        self.assertTrue(should_log_query({"error": "unknown keyword 'x'", "nearest": ["y"]}))
        self.assertFalse(should_log_query({"error": "search requires a term"}))
        self.assertTrue(should_log_query({"results": []}))

    def test_curation_tells_scopes_apart(self):
        self.vg("context", "screenplay", "--keyword", "vault", env=self.log_env)
        self.vg("context", "screenplay", "--keyword", "telemetry", env=self.log_env)
        report, _ = self.vg("curation", env=self.log_env)
        self.assertEqual(report["zero_result_queries"], 2)
        self.assertEqual(len(report["zero_result"]), 2, report["zero_result"])


if __name__ == "__main__":
    unittest.main()
