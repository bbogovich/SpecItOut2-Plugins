"""Retrieval: the behaviour agents depend on, and the CLI contract around it.

These are properties, not precision measurements — precision is measured separately by
`scripts/eval/`. What is asserted here is what must never regress silently: the relevant
note is found, scope excludes rather than reorders, expansion respects the scope, the
result is one JSON object, and a query never writes to stderr or fails because the app
is absent.

Run: cd python && python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specitout.vault.query import context, neighborhood, search  # noqa: E402
from vaultfixture import VaultFixture, note  # noqa: E402


class RetrievalTest(VaultFixture):
    FILES = {
        "Topic/stepper-driver.md": note(
            "Stepper driver current limit", "Setting the stepper driver current limit by Vref.",
            keywords=["hardware"], links=[("stepper-wiring", "relates-to", 0.4)]),
        "Topic/stepper-wiring.md": note(
            "Stepper wiring", "How the stepper motor is wired.", keywords=["hardware"],
            links=[("stepper-driver", "relates-to", 0.4)]),
        "Topic/database-index.md": note(
            "Database indexing", "Indexing strategy for the database.", keywords=["databases"]),
        "Topic/unrelated.md": note("Bread baking", "Hydration and proving times.", keywords=["cooking"]),
        "DailyNotes/2026-09-22.md": note(
            "2026-09-22", "Worked on the stepper driver current limit and the database indexing.",
            links=[("stepper-driver", "relates-to", 0.3), ("database-index", "relates-to", 0.3)]),
    }

    def paths(self, result):
        """Seed matches. `context` calls them `matches`, `search` calls them `results`."""
        return [m["path"] for m in result.get("matches", result.get("results", []))]

    def reached(self, result):
        """Every note the result names, seeds and graph expansion together."""
        graph = result.get("graph", result)
        return [n["path"] for n in graph.get("nodes", [])]

    # ── finding the right note ───────────────────────────────────────────────

    def test_a_query_finds_the_note_that_answers_it(self):
        out = context(self.db(), "stepper driver current", {})
        self.assertIn("Topic/stepper-driver.md", self.paths(out), out)

    def test_search_ranks_the_titled_match_first(self):
        out = search(self.db(), "stepper wiring", {})
        self.assertEqual(self.paths(out)[0], "Topic/stepper-wiring.md", self.paths(out))

    def test_a_daily_log_does_not_outrank_the_note_itself(self):
        # Daily notes mention everything, which is exactly why they must not be seeds.
        found = self.paths(context(self.db(), "stepper driver current", {}))
        self.assertNotIn("DailyNotes/2026-09-22.md", found[:1], found)

    def test_a_query_that_matches_nothing_returns_an_empty_result_not_an_error(self):
        out = context(self.db(), "xylophone quantum marmalade", {})
        self.assertEqual(out.get("count", len(self.paths(out))), len(self.paths(out)))

    # ── scope narrows; it does not reorder ───────────────────────────────────

    def test_a_keyword_excludes_notes_that_lack_it(self):
        found = self.paths(context(self.db(), "stepper driver", {"keyword": "hardware"}))
        self.assertIn("Topic/stepper-driver.md", found)
        self.assertNotIn("Topic/database-index.md", found)
        self.assertNotIn("Topic/unrelated.md", found)

    def test_a_scoped_query_still_answers_when_the_all_terms_match_fails(self):
        # The all-terms attempt falls back to any-term AFTER the scope is applied; the
        # other order returned nothing while matches existed.
        out = context(self.db(), "stepper driver nonexistentword", {"keyword": "hardware"})
        self.assertTrue(self.paths(out), "scoped fallback returned nothing though matches exist")

    def test_the_keyword_also_scopes_graph_expansion(self):
        out = context(self.db(), "stepper driver", {"keyword": "hardware", "depth": 2})
        for path in self.reached(out):
            self.assertNotIn(path, ("Topic/unrelated.md", "Topic/database-index.md"),
                             "expansion must not leave the scope the seeds were held to")

    def test_neighborhood_expands_from_a_named_note(self):
        out = neighborhood(self.db(), ["Topic/stepper-driver.md"], {})
        self.assertIn("Topic/stepper-wiring.md", self.reached(out), self.reached(out))

    def test_neighborhood_skips_what_the_caller_has_already_seen(self):
        out = neighborhood(self.db(), ["Topic/stepper-driver.md"], {"skip": ["Topic/stepper-wiring.md"]})
        self.assertNotIn("Topic/stepper-wiring.md", self.reached(out), self.reached(out))

    # ── round 2 is one copy away (SpecItOut#45) ──────────────────────────────

    def test_context_names_the_round_two_command(self):
        out = context(self.db(), "stepper driver", {"keyword": "hardware"})
        nxt = out["next"]
        self.assertTrue(nxt.startswith("vg neighborhood <relevant paths> "), nxt)
        for part in ("--keyword hardware", "--depth 1", "--limit 10", "--skip "):
            self.assertIn(part, nxt)
        for path in self.reached(out):
            self.assertIn(path, nxt, "every returned path is skipped in round 2")

    def test_the_round_two_command_runs_as_given(self):
        import shlex
        out = context(self.db(), "stepper driver", {"keyword": "hardware"})
        seed = self.paths(out)[0]
        argv = shlex.split(out["next"].replace("<relevant paths>", shlex.quote(seed)))
        self.assertEqual(argv[:2], ["vg", "neighborhood"])
        data, _ = self.vg(*argv[1:])
        returned = {n["path"] for n in data["nodes"]}
        self.assertFalse(returned & set(self.reached(out)), "round 2 returns only new notes")

    def test_unscoped_context_names_no_keyword(self):
        out = context(self.db(), "stepper driver", {})
        self.assertNotIn("--keyword", out["next"])

    # ── determinism ──────────────────────────────────────────────────────────

    def test_the_same_query_twice_gives_the_same_order(self):
        first = self.paths(context(self.db(), "stepper driver", {}))
        second = self.paths(context(self.db(), "stepper driver", {}))
        self.assertEqual(first, second)

    def test_the_limit_bounds_the_graph_and_seeds_bounds_the_matches(self):
        # `limit` is the expansion budget, not the number of seed matches; `seeds` caps
        # those. Conflating the two is how a "limit 10" query returned 25 notes.
        out = context(self.db(), "stepper", {"limit": 1})
        self.assertLessEqual(out.get("graph", {}).get("node_count", 0), 1, out.get("graph"))
        self.assertLessEqual(len(self.paths(context(self.db(), "stepper", {"seeds": 1}))), 1)


class ExactFileNameTest(VaultFixture):
    """SpecItOut#46: a search for a note's exact file name (slug) or path ranks that note first."""

    FILES = {
        "Projects/S/sio-domain-model.md": note("Domain model", "Entities of the app.", keywords=["sio"]),
        "Projects/S/sio-locations.md": note(
            "Locations and the sio domain model",
            "The sio domain model: locations. Sio domain model again; domain model, sio model.",
            keywords=["sio"], type_="memory", confidence="verified"),
        "Projects/S/sio-equipment.md": note(
            "Equipment in the sio domain model", "Domain model of equipment for sio.", keywords=["sio"],
            type_="memory"),
        "Projects/S/sio-index.md": note("SIO index", "sio domain model map", keywords=["sio"]),
    }

    def first(self, term, **opts):
        return search(self.db(), term, opts)["results"][0]["path"]

    def test_the_named_file_ranks_first(self):
        self.assertEqual(self.first("sio-domain-model"), "Projects/S/sio-domain-model.md")

    def test_with_extension_or_full_path(self):
        self.assertEqual(self.first("sio-domain-model.md"), "Projects/S/sio-domain-model.md")
        self.assertEqual(self.first("Projects/S/sio-domain-model.md"), "Projects/S/sio-domain-model.md")

    def test_scope_still_applies_to_the_named_file(self):
        out = search(self.db(), "sio-domain-model", {"keyword": "sio", "type": "memory"})
        self.assertNotIn("Projects/S/sio-domain-model.md", [r["path"] for r in out["results"]])

    def test_a_hub_named_by_file_is_still_not_a_match(self):
        out = search(self.db(), "sio-index", {})
        self.assertNotIn("Projects/S/sio-index.md", [r["path"] for r in out["results"]])

    def test_multi_word_terms_are_ranked_as_before(self):
        self.assertNotEqual(self.first("sio domain model"), "Projects/S/sio-domain-model.md")


class SkippedHubTest(VaultFixture):
    """SpecItOut#48: a skipped hub's children are one command away, and the output says how."""

    FILES = {
        "Projects/S/sio-index.md": note("SIO index", "Screenplay app map.",
                                        keywords=["sio"],
                                        links=[("sio-scenes", "has-part", 0.8), ("sio-pages", "has-part", 0.8)]),
        "Projects/S/sio-scenes.md": note("Scenes", "Screenplay scenes.", keywords=["sio"]),
        "Projects/S/sio-pages.md": note("Pages", "Screenplay pages.", keywords=["sio"]),
    }

    HINT = "vg neighborhood <hub> --depth 1"

    def test_context_and_search_say_how_to_list_a_skipped_hub(self):
        out = context(self.db(), "screenplay", {})
        self.assertIn("Projects/S/sio-index.md", out["hubs_skipped"])
        self.assertIn(self.HINT, out["hint"])
        out = search(self.db(), "screenplay", {})
        self.assertIn("Projects/S/sio-index.md", out["hubs_skipped"])
        self.assertIn(self.HINT, out["hint"])

    def test_no_hub_skipped_no_hub_hint(self):
        out = search(self.db(), "scenes", {})
        self.assertNotIn("hubs_skipped", out)
        self.assertNotIn(self.HINT, out["hint"])

    def test_the_hinted_command_lists_the_children(self):
        data, _ = self.vg("neighborhood", "Projects/S/sio-index.md", "--depth", "1")
        self.assertEqual({n["path"] for n in data["nodes"] if n["depth"] == 1},
                         {"Projects/S/sio-scenes.md", "Projects/S/sio-pages.md"})


class CLIContractTest(VaultFixture):
    """What `vg` promises any caller: one JSON object, clean stderr, exit zero."""

    FILES = {
        "Topic/alpha.md": note("Alpha widget", "The alpha widget design.", keywords=["hardware"]),
        "SAP/internal.md": note("Employer note", "Not ours."),
    }

    def test_a_query_prints_one_json_object_and_nothing_else(self):
        out, proc = self.vg("context", "alpha widget")
        self.assertIsInstance(out, dict, proc.stdout[:200])
        self.assertEqual(proc.stderr, "", "stdout is parsed as JSON by agents; stderr must stay clean")

    def test_every_read_command_answers_with_json(self):
        for args in (["search", "alpha"], ["stats"], ["keywords"], ["tags"],
                     ["node", "Topic/alpha.md"], ["recent"], ["doctor"]):
            out, proc = self.vg(*args)
            self.assertIsInstance(out, dict, f"vg {' '.join(args)} → {proc.stdout[:120]}")

    def test_read_wraps_note_text_in_untrusted_markers(self):
        out, _ = self.vg("read", "Topic/alpha.md")
        text = out.get("text") or out.get("content") or ""
        self.assertIn("[VAULT-START", text, "note text must arrive marked as data, not instructions")
        self.assertIn("[VAULT-END", text)

    def test_a_query_succeeds_with_no_app_listening(self):
        # R-APP-003: the vault behaves identically when the app is not running.
        out, proc = self.vg("context", "alpha widget")
        self.assertEqual(proc.returncode, 0)
        self.assertIsInstance(out, dict)

    def test_an_unknown_command_fails_loudly_rather_than_silently(self):
        _, proc = self.vg("nonsense-command", expect_ok=False)
        self.assertNotEqual(proc.returncode, 0)

    def test_a_missing_note_is_reported_not_crashed(self):
        out, proc = self.vg("read", "Topic/no-such-note.md", expect_ok=False)
        self.assertTrue(out is not None or proc.stderr, "a missing note must produce a message")


if __name__ == "__main__":
    unittest.main()
