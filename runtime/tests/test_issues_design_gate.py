"""The design gate (R-ISSUE-032, F-ISSUE-10): ready and the queue refuse implementation issues that cite a screen with
neither a mockup nor an exemption, once the design tier names a pack. Throwaway repositories only.

Covers the projects it must not disturb (no tiers, no design tier, no pack), the refusals through the API, the CLI and
the HTTP server, and the runner's own state changes, which are never refused."""
from __future__ import annotations

import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_issues_local import LocalBase, PY_ROOT  # noqa: E402

LIB = str(PY_ROOT.parent / "shared" / "lib")
if LIB not in sys.path:
    sys.path.append(LIB)

from specitout.issues import api, design_gate  # noqa: E402
from specitout.issues.model import IssueError  # noqa: E402

DESIGN = {"title": "D", "source": "design", "docs_prefix": "", "pages": "plans",
          "id_pattern": r"^(SCR|DLG)-[A-Z0-9]+-\d+$",
          "tracked": [".md", ".html", ".mockitdown"], "tracked_binary": [".png"],
          "collections": {"screens": {"dir": "screens", "file": "screen.md", "prefix": ["SCR", "DLG"]}}}
DEFINITION = {"title": "Def", "source": "definition", "docs_prefix": "definition/",
              "collections": {"requirements": {"dir": "requirements", "file": "requirement.md"}}}


class GateBase(LocalBase):
    PACK = "acme"

    def setUp(self):
        super().setUp()
        self.docs = self.tmp / "docs"
        self.write_manifest(True)
        self.write_docs(self.PACK)
        self.screen("SCR-X-01")
        self.screen("SCR-X-02", {"mockup.html": "<p>drawn</p>\n"})
        self.screen("DLG-X-03", extra={"mockup": "none — a system dialog"})
        self.screen("SCR-X-04", extra={"status": "retired"})
        self.req("R-X-001", ["SCR-X-01.E2", "SCR-X-02.E1"])
        self.req("R-X-002", ["DLG-X-03.E1"])
        self.req("R-X-003", [])

    def write_manifest(self, tiers: bool):
        sdd = {"forge": "none", "project": "Demo", "kind": "implementation", "labels": self.LABELS}
        if tiers:
            sdd["tiers"] = {"definition": {"repository": "../docs"}, "design": {"repository": "../docs"},
                            "implementation": {"repository": "."}}
        (self.proj / ".specitout" / "sdd.json").write_text(json.dumps(sdd))

    def write_docs(self, pack, design=True):
        cfg = dict(DESIGN)
        if pack:
            cfg["mockups"] = {"pack": pack}
        tiers = {"definition": DEFINITION}
        if design:
            tiers["design"] = cfg
        p = self.docs / ".specitout" / "docs.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"docs": "docs", "tiers": tiers}))

    def put(self, rel, text):
        f = self.docs / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)

    def screen(self, sid, files=None, extra=None):
        meta = {"id": sid, "title": sid, "status": "draft", "version": "pending", "rev": 0, **(extra or {})}
        self.put(f"design/screens/{sid}/screen.md", "---\n" + "\n".join(f"{k}: {v}" for k, v in meta.items())
                 + "\n---\nE1: element | source | behaviour\n")
        for n, t in (files or {}).items():
            self.put(f"design/screens/{sid}/{n}", t)

    def req(self, rid, design):
        d = f"design: [{', '.join(design)}]\n" if design else ""
        self.put(f"definition/requirements/{rid}/requirement.md", f"---\nid: {rid}\ntitle: {rid}\nstatus: active\n{d}---\nC1: a clause\n")

    def make(self, refs, ready=False, actor="agent:claude", **kw):
        return api.create(self.ctx, project=self.P, title="T", issue_type="feature", body="Do it.", spec_refs=refs,
                          labels=["ready"] if ready else None, actor=actor, **kw)

    def count(self):
        return api.list_issues(self.ctx, project=self.P, state="all")["count"]

    def gate_error(self, fn):
        with self.assertRaises(IssueError) as cm:
            fn()
        return cm.exception


class TestRefusals(GateBase):
    def test_create_ready_refused_via_requirement_and_nothing_created(self):
        err = self.gate_error(lambda: self.make(["R-X-001"], ready=True))
        self.assertEqual(str(err), 'the new issue cites screens with neither a mockup nor an exemption: SCR-X-01 (via R-X-001); '
                         'draw each in the acme pack or exempt it (vio-docs mockups exempt <ID> --reason "…" --issue <n>), '
                         'then retry — nothing was changed')
        self.assertEqual(err.details, {"mockups_missing": [{"issue": None, "screen": "SCR-X-01", "via": "R-X-001"}], "pack": "acme"})
        self.assertEqual(self.count(), 0)

    def test_direct_citation_has_no_via_and_clause_citations_count(self):
        err = self.gate_error(lambda: self.make(["SCR-X-01.E1", "R-X-001"], ready=True))
        self.assertEqual(err.details["mockups_missing"], [{"issue": None, "screen": "SCR-X-01", "via": None},
                                                          {"issue": None, "screen": "SCR-X-01", "via": "R-X-001"}])
        self.assertIn("SCR-X-01, SCR-X-01 (via R-X-001)", str(err))

    def test_drawn_exempt_retired_unknown_and_qualified_citations_pass(self):
        for refs in (["SCR-X-02"], ["DLG-X-03.E1"], ["R-X-002"], ["SCR-X-04"], ["R-X-003"], ["Lib:SCR-X-01"],
                     ["SCR-NOPE-9"], ["R-UNKNOWN-1"], ["app/page.md#r-1"]):
            out = self.make(refs, ready=True)
            self.assertEqual(out["created"]["lifecycle"], "ready", refs)
            self.assertNotIn("design_gate", out)

    def test_not_ready_creation_and_other_types_are_not_gated(self):
        self.assertEqual(self.make(["SCR-X-01"])["created"]["lifecycle"], "triage")
        bug = api.create(self.ctx, project=self.P, title="b", issue_type="bug", body="x", spec_refs=["SCR-X-01"], actor="human:brian")
        self.assertEqual(bug["created"]["lifecycle"], "triage")

    def test_label_ready_refused_labels_unchanged_then_exemption_lets_it_through(self):
        n = self.make(["R-X-001"])["created"]["id"]
        before = api.show(self.ctx, project=self.P, n=n)["labels"]
        err = self.gate_error(lambda: api.label(self.ctx, project=self.P, n=n, set_label="ready", actor="agent:claude"))
        self.assertIn(f"issue #{n} cites screens", str(err))
        self.assertIn(f'--issue {n}), then retry', str(err))
        self.assertEqual(err.details["mockups_missing"], [{"issue": n, "screen": "SCR-X-01", "via": "R-X-001"}])
        self.assertEqual(api.show(self.ctx, project=self.P, n=n)["labels"], before)
        self.screen("SCR-X-01", extra={"mockup": "none — wip"})
        self.assertEqual(api.label(self.ctx, project=self.P, n=n, set_label="ready", actor="agent:claude")["lifecycle"], "ready")

    def test_enqueue_refused_with_and_without_plan_and_the_batch_queues_nothing(self):
        self.write_docs(None)
        a = self.make(["R-X-003"], ready=True)["created"]["id"]
        b = self.make(["SCR-X-01"], ready=True)["created"]["id"]       # no pack yet: allowed
        c = self.make(["R-X-001"], ready=True)["created"]["id"]
        self.write_docs(self.PACK)
        for kw in ({}, {"plan": True}):
            err = self.gate_error(lambda: api.enqueue(self.ctx, project=self.P, ids=[a, b, c], action="implement",
                                                      actor="agent:claude", **kw))
            self.assertEqual([(x["issue"], x["screen"]) for x in err.details["mockups_missing"]],
                             [(b, "SCR-X-01"), (c, "SCR-X-01")])
            self.assertIn("no issue in this batch was queued", str(err))
            self.assertEqual(api.queue(self.ctx, project=self.P)["count"], 0)
        # other actions are not gated
        self.assertEqual(api.enqueue(self.ctx, project=self.P, ids=[b], action="review", actor="agent:claude")["count"], 1)

    def test_enqueue_passes_once_every_screen_is_drawn_or_exempt(self):
        n = self.make(["SCR-X-02", "R-X-002"], ready=True)["created"]["id"]
        self.assertEqual(api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="agent:claude")["count"], 1)


class TestNothingRefused(GateBase):
    def test_no_tiers_in_manifest(self):
        self.write_manifest(False)
        out = self.make(["SCR-X-01"], ready=True)
        self.assertNotIn("design_gate", out)
        self.assertEqual(api.enqueue(self.ctx, project=self.P, ids=[out["created"]["id"]], action="implement",
                                     actor="agent:claude")["count"], 1)

    def test_no_design_tier(self):
        self.write_docs(None, design=False)
        self.assertNotIn("design_gate", self.make(["SCR-X-01"], ready=True))

    def test_design_tier_names_no_pack(self):
        for mk in (None, {"pack": ""}, {}, "x"):
            self.write_docs(None)
            if mk is not None:
                dj = json.loads((self.docs / ".specitout" / "docs.json").read_text())
                dj["tiers"]["design"]["mockups"] = mk
                (self.docs / ".specitout" / "docs.json").write_text(json.dumps(dj))
            out = self.make(["SCR-X-01", "R-X-001"], ready=True)
            self.assertNotIn("design_gate", out)
            api.enqueue(self.ctx, project=self.P, ids=[out["created"]["id"]], action="implement", actor="agent:claude", plan=True)
            api.cancel(self.ctx, project=self.P, n=out["created"]["id"], actor="agent:claude")

    def test_a_specification_project_without_tiers_and_a_missing_docs_repo(self):
        shutil.rmtree(self.docs)
        out = self.make(["SCR-X-01"], ready=True)
        self.assertNotIn("design_gate", out)

    def test_no_library_is_not_even_imported_without_a_pack(self):
        self.write_docs(None)
        with mock.patch.object(design_gate, "_library", side_effect=AssertionError("imported")):
            self.assertNotIn("design_gate", self.make(["SCR-X-01"], ready=True))


class TestUnavailable(GateBase):
    def test_library_failing_to_load_refuses_nothing_and_says_so(self):
        with mock.patch.object(design_gate, "_library", side_effect=ImportError("no sio_tiers")):
            out = self.make(["SCR-X-01"], ready=True)
            self.assertEqual(out["design_gate"], "unavailable: no sio_tiers")
            n = out["created"]["id"]
            q = api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="agent:claude")
            self.assertTrue(q["design_gate"].startswith("unavailable"))
            m2 = self.make(["SCR-X-01"])["created"]["id"]
            self.assertTrue(api.label(self.ctx, project=self.P, n=m2, set_label="ready", actor="agent:claude")["design_gate"].startswith("unavailable"))

    def test_a_tier_that_does_not_load_refuses_nothing(self):
        self.screen("SCR-X-05")
        self.put("design/more/SCR-X-05/screen.md", (self.docs / "design/screens/SCR-X-05/screen.md").read_text())
        out = self.make(["SCR-X-01"], ready=True)
        self.assertIn("duplicate item id", out["design_gate"])

    def test_unreadable_docs_json_is_unavailable(self):
        (self.docs / ".specitout" / "docs.json").write_text("{not json")
        self.assertTrue(self.make(["SCR-X-01"], ready=True)["design_gate"].startswith("unavailable"))

    def test_gate_note_is_absent_when_the_gate_does_not_apply(self):
        with mock.patch.object(design_gate, "_library", side_effect=ImportError("x")):
            self.assertNotIn("design_gate", self.make(["SCR-X-01"]))


class TestRunnerNotStranded(GateBase):
    def test_entries_planned_before_the_pack_survive_and_dispatch(self):
        self.write_docs(None)
        n = self.make(["R-X-001"], ready=True)["created"]["id"]
        api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="agent:claude", plan=True)
        self.write_docs(self.PACK)
        entries = api.queue(self.ctx, project=self.P)["entries"]
        self.assertEqual([e["state"] for e in entries], ["planned"])
        out = api.dispatch(self.ctx, project=self.P, actor="agent:claude")
        self.assertEqual([e["issue"] for e in out["started"]], [n])
        self.assertEqual(api.queue(self.ctx, project=self.P)["entries"][0]["state"], "waiting")

    def test_start_finish_and_the_runs_own_labels_after_the_pack_is_named(self):
        self.write_docs(None)
        n = self.make(["R-X-001"], ready=True)["created"]["id"]
        run = "run-1"
        api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="agent:claude", run=run)
        self.write_docs(self.PACK)
        api.queue_start(self.ctx, project=self.P, n=n, run=run, actor="agent:claude")
        # a failed or interrupted build may put the issue back at ready, as the run holding the entry
        api.label(self.ctx, project=self.P, n=n, set_label="in-progress", actor="agent:claude", run=run)
        api.label(self.ctx, project=self.P, n=n, set_label="ready", actor="agent:claude", run=run)
        out = api.queue_finish(self.ctx, project=self.P, n=n, run=run, result="failed", actor="agent:claude")
        self.assertEqual(out["state"], "failed")

    def test_a_review_run_finishing_with_ready_is_not_refused(self):
        self.write_docs(None)
        n = self.make(["R-X-001"])["created"]["id"]
        run = "run-r"
        api.enqueue(self.ctx, project=self.P, ids=[n], action="review", actor="agent:claude", run=run)
        self.write_docs(self.PACK)
        api.queue_start(self.ctx, project=self.P, n=n, run=run, actor="agent:claude")
        out = api.queue_finish(self.ctx, project=self.P, n=n, run=run, result="done", outcome="ready", actor="agent:claude")
        self.assertEqual(out["state"], "done")
        # ...but nothing builds from it: the implement trigger refuses
        self.gate_error(lambda: api.enqueue(self.ctx, project=self.P, ids=[n], action="implement", actor="agent:claude"))

    def test_setting_ready_on_a_ready_issue_is_not_a_move(self):
        self.write_docs(None)
        n = self.make(["R-X-001"], ready=True)["created"]["id"]
        self.write_docs(self.PACK)
        api.label(self.ctx, project=self.P, n=n, set_label="ready", actor="agent:claude", add=["ui"])


class TestFrontEnds(GateBase):
    def cli(self, *args, lib=True):
        env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(PY_ROOT)] + ([LIB] if lib else [])), "SPECITOUT_ACTOR": "agent:claude"}
        r = subprocess.run([sys.executable, "-m", "specitout.sio", *args], cwd=self.proj, capture_output=True, text=True, env=env)
        return r.returncode, json.loads(r.stdout)

    def test_cli_create_label_enqueue(self):
        code, out = self.cli("issues", "create", "--title", "t", "--type", "feature", "--body", "b", "--spec-ref", "R-X-001", "--label", "ready")
        self.assertEqual(code, 1)
        self.assertEqual((out["pack"], out["mockups_missing"][0]["screen"]), ("acme", "SCR-X-01"))
        self.assertEqual(self.count(), 0)
        self.write_docs(None)
        code, out = self.cli("issues", "create", "--title", "t", "--type", "feature", "--body", "b", "--spec-ref", "R-X-001", "--label", "ready")
        self.assertEqual(code, 0)
        self.write_docs(self.PACK)
        code, out = self.cli("issues", "enqueue", "1", "--action", "implement")
        self.assertEqual((code, out["mockups_missing"][0]["issue"]), (1, 1))
        code, out = self.cli("issues", "enqueue", "1", "--action", "implement", "--plan")
        self.assertEqual(code, 1)
        n = self.make(["R-X-001"])["created"]["id"]
        code, out = self.cli("issues", "label", str(n), "--set", "ready")
        self.assertEqual(code, 1)
        self.assertIn("mockups_missing", out)

    def test_cli_without_the_library_on_the_path_is_unavailable_not_refused(self):
        code, out = self.cli("issues", "create", "--title", "t", "--type", "feature", "--body", "b", "--spec-ref", "R-X-001", "--label", "ready", lib=False)
        self.assertEqual(code, 0)
        self.assertTrue(out["design_gate"].startswith("unavailable"))

    def test_http_refuses_alike(self):
        env = {**os.environ, "VG_CONFIG": str(self.cfg_path), "PYTHONPATH": os.pathsep.join([str(PY_ROOT), LIB])}
        ctx = self.new_ctx()
        api.sync(ctx, project=self.P)
        ctx.close()
        proc = subprocess.Popen([sys.executable, "-m", "specitout.issues.server", "--port", "0", "--token", "t0k3n-for-tests-0123456789abcdef",
                                 "--workspaces", str(self.ws_path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
        try:
            port = int(json.loads(proc.stdout.readline())["url"].rsplit(":", 1)[1])

            def call(method, path, body):
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
                self.addCleanup(c.close)
                raw = json.dumps(body).encode()
                c.request(method, path, body=raw, headers={"Host": f"127.0.0.1:{port}", "Authorization": "Bearer t0k3n-for-tests-0123456789abcdef",
                                                           "X-SpecItOut-Actor": "agent:claude", "Content-Type": "application/json"})
                r = c.getresponse()
                return r.status, json.loads(r.read() or b"null")
            B = "/repos/local/Demo"
            st, out = call("POST", f"{B}/issues", {"title": "t", "type": "feature", "body": "b", "spec_refs": ["R-X-001"], "labels": ["ready"]})
            self.assertEqual((st, out["mockups_missing"][0]["screen"]), (422, "SCR-X-01"))
            n = self.make(["R-X-001"])["created"]["id"]
            st, out = call("PATCH", f"{B}/issues/{n}", {"label": "ready"})
            self.assertEqual((st, out["pack"]), (422, "acme"))
            self.write_docs(None)
            m2 = self.make(["R-X-001"], ready=True)["created"]["id"]
            self.write_docs(self.PACK)
            for body in ({"issues": [m2], "action": "implement"}, {"issues": [m2], "action": "implement", "plan": True}):
                st, out = call("POST", f"{B}/queue", body)
                self.assertEqual((st, out["mockups_missing"][0]["issue"]), (422, m2))
        finally:
            proc.terminate()
            proc.wait(timeout=10)
            proc.stdout.close()
            proc.stderr.close()


if __name__ == "__main__":
    unittest.main()
