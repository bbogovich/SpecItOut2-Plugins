"""Telemetry publisher — R-APP-003 / R-TEL-002 / R-TEL-003.

Mostly about what must NOT happen: no blocking, no stdout noise, no non-zero exit, no
crash when nothing is listening — the properties an innocent refactor destroys."""

import json
import time
import unittest

from _vgutil import Receiver, free_port, run_vg
from specitout.vault.telemetry import collect_results, note_created_event, publish_event, query_event


class PublishTests(unittest.TestCase):
    def test_nothing_listening_is_a_non_event(self):
        port = free_port()
        t0 = time.monotonic()
        publish_event({"monitor": {"enabled": True, "port": port}}, query_event("context", {}, None, []))
        self.assertLess((time.monotonic() - t0) * 1000, 50, "returns immediately (never awaits delivery)")
        time.sleep(0.3)  # a refused connection must not crash anything later

    def test_disabled_missing_malformed_are_inert(self):
        for cfg in ({"monitor": {"enabled": False, "port": 4721}}, {}, None,
                    {"monitor": {"enabled": True, "port": "not-a-port"}},
                    {"monitor": {"enabled": True, "port": 99999}}):
            publish_event(cfg, {"event": "query"})

    def test_live_receiver_gets_well_formed_event(self):
        r = Receiver()
        publish_event({"monitor": {"enabled": True, "port": r.port}}, query_event(
            "context", {"question": "how does capture link notes", "depth": 2}, "seed: FTS5 MATCH ...",
            [{"path": "a.md", "title": "A", "score": 0.4, "depth": 0},
             {"path": "b.md", "title": "B", "score": 0.2, "depth": 1}], 12))
        time.sleep(0.4)
        r.close()
        self.assertEqual(len(r.events), 1)
        e = r.events[0]["json"]
        self.assertEqual((r.events[0]["url"], r.events[0]["method"]), ("/events", "POST"))
        self.assertEqual(e["event"], "query")
        self.assertIsInstance(e["ts"], str)
        self.assertIsInstance(e["vgVersion"], str)
        self.assertIsInstance(e["pid"], int)
        self.assertEqual(e["arguments"]["question"], "how does capture link notes")
        self.assertIsInstance(e["queryString"], str)
        self.assertEqual((e["resultCount"], len(e["results"])), (2, 2))
        self.assertEqual((e["results"][0]["depth"], e["results"][1]["depth"]), (0, 1))

    def test_note_created_shape(self):
        ev = note_created_event("memory", {"path": "Memory/x.md", "type": "memory", "title": "X",
                                           "links": 2, "backlinked": ["Projects/y.md"]})
        self.assertEqual((ev["event"], ev["path"], ev["noteType"], ev["linkCount"], len(ev["backlinked"])),
                         ("note_created", "Memory/x.md", "memory", 2, 1))


class CollectResultsTests(unittest.TestCase):
    def test_path_bare_strings_normalised_with_hop_depth(self):
        rows = collect_results({"src": "a.md", "dst": "d.md", "hops": 3,
                                "path": ["a.md", "b.md", "c.md", "d.md"], "steps": []})
        self.assertTrue(all(isinstance(r["path"], str) for r in rows))
        self.assertEqual((rows[0]["depth"], rows[3]["depth"]), (0, 3))

    def test_search_passthrough(self):
        rows = collect_results({"results": [{"path": "x.md", "score": 0.3}]})
        self.assertEqual([r["path"] for r in rows], ["x.md"])

    def test_context_matches_plus_expansion_without_duplicates(self):
        rows = collect_results({"matches": [{"path": "m.md"}],
                                "graph": {"nodes": [{"path": "m.md"}, {"path": "g.md", "depth": 1}]}})
        self.assertEqual(len(rows), 2)
        self.assertEqual(sum(r["path"] == "m.md" for r in rows), 1)

    def test_unknown_shape_is_empty(self):
        self.assertEqual(collect_results({"weird": True}), [])
        self.assertEqual(collect_results(None), [])


class CliUnaffectedByAbsentAppTests(unittest.TestCase):
    """R-APP-003: the CLI is unaffected when the app is absent."""

    def test_no_receiver(self):
        dead = free_port()
        with_tel, ms_with = run_vg(["context", "vault graph"], {"VG_MONITOR_PORT": str(dead), "VG_MONITOR_ENABLED": "1"})
        without, ms_without = run_vg(["context", "vault graph"], {"VG_MONITOR_ENABLED": "0"})
        self.assertEqual(with_tel.returncode, 0)
        json.loads(with_tel.stdout)
        self.assertEqual(with_tel.stderr.strip(), "")
        # Scores carry a Date.now() recency term, so two runs a few ms apart can round
        # differently in the last digit; compare everything except the scores.
        a, b = json.loads(with_tel.stdout), json.loads(without.stdout)
        for d in (a, b):
            for m in d.get("matches", []):
                m.pop("score", None)
        a.pop("queryId", None); b.pop("queryId", None)   # each run gets its own transaction id
        self.assertEqual(a, b)
        self.assertLess(ms_with - ms_without, 250, f"+{ms_with - ms_without:.0f}ms")

    def test_end_to_end_real_run_reaches_real_receiver(self):
        r = Receiver()
        res, _ = run_vg(["context", "vault graph query"], {"VG_MONITOR_PORT": str(r.port), "VG_MONITOR_ENABLED": "1"})
        time.sleep(0.4)
        r.close()
        self.assertEqual(res.returncode, 0)
        q = next((e["json"] for e in r.events if (e["json"] or {}).get("event") == "query"), None)
        self.assertIsNotNone(q)
        self.assertEqual(q["command"], "context")
        self.assertIn("FTS5 MATCH", q["queryString"])
        self.assertEqual(q["resultCount"], len(q["results"]))


if __name__ == "__main__":
    unittest.main()
