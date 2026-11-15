"""The issue HTTP API server (R-ISSUE-007), launched exactly as the app launches it.

Each route's response is compared with the result of calling the same `specitout.issues.api`
function directly — the property that matters is that the HTTP API and the CLI cannot
disagree. The security checks (Host, Origin, token) are tested as refusals, because a
loopback server without them can be driven by any web page the user visits.

Throwaway repositories only.
"""

from __future__ import annotations

import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PYROOT = HERE.parent
sys.path.insert(0, str(PYROOT))

from specitout.config import load_config  # noqa: E402
from specitout.issues import api  # noqa: E402

TOKEN = "t0k3n-for-tests-0123456789abcdef"


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="sio-server-"))
        cls.proj = cls.tmp / "proj"
        cls.spec = cls.tmp / "spec"
        for root, sdd in ((cls.proj, {"forge": "none", "project": "Demo", "kind": "implementation",
                                      "labels": [{"name": "ui", "description": "The interface"}]}),
                          (cls.spec, {"forge": "none", "project": "DemoSpec", "kind": "specification",
                                      "labels": [{"name": "app", "description": "App requirements"}]})):
            root.mkdir()
            git(root, "init", "-q", "-b", "main")
            git(root, "config", "user.email", "t@example.com")
            git(root, "config", "user.name", "Test")
            (root / ".specitout").mkdir()
            (root / ".specitout" / "sdd.json").write_text(json.dumps(sdd))
            (root / "README.md").write_text("code\n")
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "init")

        cls.cfg_path = cls.tmp / "cfg.json"
        cls.cfg_path.write_text(json.dumps({"issues": {
            "db": str(cls.tmp / "state" / "issues.sqlite"),
            "worktrees": str(cls.tmp / "state" / "worktrees")}}))
        cls.ws_path = cls.tmp / "workspaces.json"
        cls.ws_path.write_text(json.dumps({"version": 1, "workspaces": []}))
        cls.saved_env = os.environ.get("VG_CONFIG")
        os.environ["VG_CONFIG"] = str(cls.cfg_path)

        # The project must be known to the index before it is served (by sync or earlier use).
        ctx = cls.ctx()
        api.create(ctx, project=str(cls.proj), title="Seed feature", issue_type="feature",
                   body="seed", spec_refs=["app/x.md#r-x-001"], actor="human:brian")
        api.sync(ctx, project=str(cls.spec))
        ctx.close()

        env = {**os.environ, "VG_CONFIG": str(cls.cfg_path), "PYTHONPATH": str(PYROOT)}
        cls.proc = subprocess.Popen(
            [sys.executable, "-m", "specitout.issues.server", "--port", "0", "--token", TOKEN,
             "--workspaces", str(cls.ws_path)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
        cls.ready = json.loads(cls.proc.stdout.readline())
        cls.port = int(cls.ready["url"].rsplit(":", 1)[1])

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait(timeout=10)
        cls.proc.stdout.close()
        cls.proc.stderr.close()
        if cls.saved_env is None:
            os.environ.pop("VG_CONFIG", None)
        else:
            os.environ["VG_CONFIG"] = cls.saved_env
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def ctx(cls):
        return api.Context(load_config(), workspaces_path=cls.ws_path)

    def call(self, method, path, body=None, *, token=TOKEN, host=None, origin=None, actor="human:brian",
             run=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
            conn.putheader("Host", host or f"127.0.0.1:{self.port}")
            if token is not None:
                conn.putheader("Authorization", f"Bearer {token}")
            if origin is not None:
                conn.putheader("Origin", origin)
            if actor is not None:
                conn.putheader("X-SpecItOut-Actor", actor)
            if run is not None:
                conn.putheader("X-SpecItOut-Run", run)
            raw = json.dumps(body).encode() if body is not None else b""
            conn.putheader("Content-Type", "application/json")
            conn.putheader("Content-Length", str(len(raw)))
            conn.endheaders(raw)
            resp = conn.getresponse()
            data = resp.read()
            return resp.status, (json.loads(data) if data else None)
        finally:
            conn.close()

    def direct(self, fn, **kw):
        ctx = self.ctx()
        try:
            return fn(ctx, project=str(self.proj), **kw)
        finally:
            ctx.close()

    B = "/repos/local/Demo"

    # ── launch contract ───────────────────────────────────────────────────────
    def test_ready_line_is_the_contract(self):
        self.assertEqual(self.ready["event"], "listening")
        self.assertTrue(self.ready["url"].startswith("http://127.0.0.1:"))

    def test_bound_to_loopback_only(self):
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            probe.connect(("10.255.255.255", 1))
            lan_ip = probe.getsockname()[0]
        except OSError:
            self.skipTest("no non-loopback interface")
        finally:
            probe.close()
        if lan_ip.startswith("127."):
            self.skipTest("no non-loopback interface")
        with self.assertRaises(OSError):
            socket.create_connection((lan_ip, self.port), timeout=3).close()

    # ── security refusals ─────────────────────────────────────────────────────
    def test_missing_token_is_401(self):
        self.assertEqual(self.call("GET", f"{self.B}/issues", token=None)[0], 401)

    def test_wrong_token_is_401(self):
        self.assertEqual(self.call("GET", f"{self.B}/issues", token="wrong-token-0123456789")[0], 401)

    def test_wrong_host_is_rejected(self):
        status, _ = self.call("GET", f"{self.B}/issues", host=f"evil.example:{self.port}")
        self.assertEqual(status, 421)

    def test_localhost_host_is_accepted(self):
        self.assertEqual(self.call("GET", f"{self.B}/issues", host=f"localhost:{self.port}")[0], 200)

    def test_foreign_origin_is_rejected(self):
        self.assertEqual(self.call("GET", f"{self.B}/issues", origin="https://evil.example")[0], 403)

    def test_same_origin_is_accepted(self):
        self.assertEqual(self.call("GET", f"{self.B}/issues", origin=f"http://127.0.0.1:{self.port}")[0], 200)

    def test_write_without_actor_is_400(self):
        status, _ = self.call("POST", f"{self.B}/issues", {"title": "x", "type": "bug"}, actor=None)
        self.assertEqual(status, 400)

    def test_unknown_repo_is_404(self):
        self.assertEqual(self.call("GET", "/repos/local/NoSuchProject/issues")[0], 404)

    def test_unknown_route_is_404(self):
        self.assertEqual(self.call("GET", "/nowhere")[0], 404)
        self.assertEqual(self.call("DELETE", f"{self.B}/issues/1")[0], 404)

    def test_invalid_json_is_400(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        conn.request("POST", f"{self.B}/issues", body=b"{not json",
                     headers={"Authorization": f"Bearer {TOKEN}", "X-SpecItOut-Actor": "human:brian",
                              "Content-Type": "application/json"})
        resp = conn.getresponse()
        resp.read()
        conn.close()
        self.assertEqual(resp.status, 400)

    # ── routes equal the direct API ───────────────────────────────────────────
    def test_list_equals_api(self):
        status, body = self.call("GET", f"{self.B}/issues?state=all")
        self.assertEqual(status, 200)
        self.assertEqual(body, self.direct(api.list_issues, state="all"))

    def test_show_equals_api(self):
        self.assertEqual(self.call("GET", f"{self.B}/issues/1")[1], self.direct(api.show, n=1))
        self.assertEqual(self.call("GET", f"{self.B}/issues/1?full=true")[1], self.direct(api.show, n=1, full=True))

    def test_create_then_read_back(self):
        status, body = self.call("POST", f"{self.B}/issues",
                                 {"title": "New feature", "type": "feature", "body": "why",
                                  "spec_refs": ["app/x.md"]})
        self.assertEqual(status, 201)
        n = body["created"]["id"]
        shown = self.direct(api.show, n=n)
        for k in ("id", "title", "type", "state", "labels"):
            self.assertEqual(body["created"][k], shown[k])

    def test_comments_equal_api(self):
        status, _ = self.call("POST", f"{self.B}/issues/1/comments", {"body": "A note."})
        self.assertEqual(status, 201)
        self.assertEqual(self.call("GET", f"{self.B}/issues/1/comments")[1], self.direct(api.comments, n=1))

    def test_patch_edit_label_state(self):
        _, created = self.call("POST", f"{self.B}/issues",
                               {"title": "Patch me", "type": "feature", "spec_refs": ["app/x.md"]})
        n = created["created"]["id"]
        status, body = self.call("PATCH", f"{self.B}/issues/{n}",
                                 {"title": "Patched", "label": "ready", "spec_refs": ["app/y.md"]})
        self.assertEqual(status, 200)
        self.assertEqual(body, self.direct(api.show, n=n))
        self.assertEqual(body["title"], "Patched")
        self.assertIn("ready", body["labels"])
        status, body = self.call("PATCH", f"{self.B}/issues/{n}", {"state": "closed", "state_reason": "not_planned"})
        self.assertEqual((status, body["state"], body["state_reason"]), (200, "closed", "not_planned"))
        status, body = self.call("PATCH", f"{self.B}/issues/{n}", {"state": "open"})
        self.assertEqual((status, body["state"]), (200, "open"))

    def test_agent_approved_is_422_and_unchanged(self):
        before = self.direct(api.show, n=1)["labels"]
        status, body = self.call("PATCH", f"{self.B}/issues/1", {"label": "approved"}, actor="agent:claude")
        self.assertEqual(status, 422)
        self.assertIn("human", body["message"])
        self.assertEqual(self.direct(api.show, n=1)["labels"], before)

    def test_client_enforcement_surfaces_as_422(self):
        status, body = self.call("POST", f"{self.B}/issues", {"title": "No refs", "type": "feature"},
                                 actor="agent:claude")
        self.assertEqual(status, 422)
        self.assertIn("spec", body["message"])

    def test_sync(self):
        status, body = self.call("POST", f"{self.B}/sync", {"reindex": True})
        self.assertEqual(status, 200)
        self.assertEqual(body["synced"][0]["project"], "Demo")

    def test_sync_status(self):
        # R-ISSUE-026: what the project card shows, read from the database, no network.
        status, body = self.call("GET", f"{self.B}/sync")
        self.assertEqual(status, 200)
        self.assertEqual(body["projects"][0]["project"], "Demo")
        self.assertEqual((body["projects"][0]["pending"], body["projects"][0]["conflicted"]), (0, 0))

    # ── spec 1.4.0 routes: labels, anchored listing, notes ────────────────────
    S = "/repos/local/DemoSpec"
    ANCHOR = {"page": "app/monitoring.md", "heading-path": ["Monitoring", "R-MON-004 — Diagram"],
              "block": {"type": "paragraph", "index": 2}, "quote": "Selecting a query MUST display",
              "spec-version": "1.4.0"}

    def spec_direct(self, fn, **kw):
        ctx = self.ctx()
        try:
            return fn(ctx, project=str(self.spec), **kw)
        finally:
            ctx.close()

    def test_labels_route_equals_api(self):
        status, body = self.call("GET", f"{self.B}/labels")
        self.assertEqual(status, 200)
        self.assertEqual(body, self.direct(api.labels))
        self.assertEqual([x["name"] for x in body["labels"]], ["ui"])
        self.assertEqual(self.call("POST", f"{self.B}/labels", {})[0], 404)

    def test_kind_is_enforced_over_http(self):
        status, body = self.call("POST", f"{self.S}/issues", {"title": "x", "type": "feature",
                                                                "spec_refs": ["app/x.md"]})
        self.assertEqual(status, 422)
        self.assertIn("specification project", body["message"])

    def test_anchored_create_and_page_listing(self):
        status, body = self.call("POST", f"{self.S}/issues", {"title": "Diagram wording", "type": "correction",
                                                                "anchor": self.ANCHOR})
        self.assertEqual(status, 201)
        n = body["created"]["id"]
        self.assertEqual(body["created"]["anchor"], self.ANCHOR)
        status, listed = self.call("GET", f"{self.S}/issues?anchor_page=app/monitoring.md")
        self.assertEqual(status, 200)
        self.assertEqual(listed, self.spec_direct(api.list_issues, anchor_page="app/monitoring.md"))
        self.assertIn(n, [i["id"] for i in listed["issues"]])
        self.assertTrue(all("body" not in i and i["anchor"]["page"] == "app/monitoring.md"
                            for i in listed["issues"]))
        status, bad = self.call("POST", f"{self.S}/issues", {"title": "x", "type": "correction",
                                                              "anchor": {"page": "app/x.md"}})
        self.assertEqual(status, 422)
        self.assertIn("anchor", bad["message"])

    def test_notes_add_list_promote(self):
        status, body = self.call("POST", f"{self.S}/notes", {"page": "app/monitoring.md", "anchor": self.ANCHOR,
                                                              "body": "Revisit after layout."})
        self.assertEqual(status, 201)
        nid = body["created"]["id"]
        status, listed = self.call("GET", f"{self.S}/notes?page=app/monitoring.md")
        self.assertEqual(status, 200)
        self.assertEqual(listed, self.spec_direct(api.notes_list, page="app/monitoring.md"))
        self.assertIn(nid, [x["id"] for x in listed["notes"]])
        self.assertEqual(self.call("GET", f"{self.S}/notes")[0], 422)
        status, promoted = self.call("POST", f"{self.S}/notes/{nid}/promote",
                                     {"type": "clarification", "title": "What does the diagram show?"})
        self.assertEqual(status, 201)
        self.assertEqual(promoted["note"]["promoted_to"], promoted["issue"]["id"])
        self.assertEqual(self.call("POST", f"{self.S}/notes/{nid}/promote",
                                   {"type": "clarification", "title": "again"})[0], 422)
        # no route edits a note, and promote exists only under /notes
        self.assertEqual(self.call("PATCH", f"{self.S}/notes/{nid}", {"body": "x"})[0], 404)
        self.assertEqual(self.call("POST", f"{self.S}/issues/1/promote", {})[0], 404)

    def test_notes_write_requires_actor(self):
        status, _ = self.call("POST", f"{self.S}/notes", {"page": "app/monitoring.md", "anchor": self.ANCHOR,
                                                           "body": "x"}, actor=None)
        self.assertEqual(status, 400)

    def test_notes_served_on_an_implementation_project(self):
        # Since 1.17.0 notes serve implementation sites too (R-DOC-010)
        status, body = self.call("GET", f"{self.B}/notes?page=guide.md")
        self.assertEqual((status, body["count"]), (200, 0))

    # ── the work queue (R-ISSUE-015..018) ─────────────────────────────────────
    def _ready_issue(self, title):
        status, out = self.call("POST", f"{self.B}/issues",
                                {"title": title, "type": "feature", "spec_refs": ["app/x.md#r-x-001"]})
        self.assertEqual(status, 201)
        n = out["created"]["id"]
        self.assertEqual(self.call("PATCH", f"{self.B}/issues/{n}", {"label": "ready"})[0], 200)
        return n

    def test_queue_round_trip_over_http(self):
        a, b = self._ready_issue("Queue A"), self._ready_issue("Queue B")
        status, out = self.call("POST", f"{self.B}/queue", {"issues": [a, b], "action": "implement"})
        self.assertEqual(status, 201)
        run = out["run"]
        self.assertEqual([e["issue"] for e in out["entries"]], [a, b])

        status, listed = self.call("GET", f"{self.B}/queue?state=active")
        self.assertEqual(status, 200)
        self.assertEqual([e["issue"] for e in listed["entries"]], [a, b])

        status, resumed = self.call("GET", f"{self.B}/queue/resume")
        self.assertEqual((status, resumed["resume_at"]["issue"]), (200, a))

        self.assertEqual(self.call("POST", f"{self.B}/queue/{a}/start", {"run": run})[0], 200)
        status, fin = self.call("POST", f"{self.B}/queue/{a}/finish", {"run": run, "result": "done"})
        self.assertEqual((status, fin["state"]), (200, "done"))
        self.assertEqual(self.call("GET", f"{self.B}/queue/resume")[1]["resume_at"]["issue"], b)

        status, cancelled = self.call("POST", f"{self.B}/queue/cancel", {"run": run})
        self.assertEqual((status, cancelled["count"]), (200, 1))

    def test_the_refusals_hold_over_http_too(self):
        n = self._ready_issue("Queue locked")
        run = self.call("POST", f"{self.B}/queue", {"issues": [n], "action": "implement"})[1]["run"]
        # R-ISSUE-016: a second trigger is refused and names the holding run
        status, body = self.call("POST", f"{self.B}/queue", {"issues": [n], "action": "implement"})
        self.assertEqual(status, 422)
        self.assertIn(run, body["message"])
        # R-ISSUE-017: mutation refused, comment allowed, the holding run let through
        status, body = self.call("PATCH", f"{self.B}/issues/{n}", {"label": "in-review"})
        self.assertEqual(status, 422)
        self.assertIn(run, body["message"])
        self.assertEqual(self.call("POST", f"{self.B}/issues/{n}/comments", {"body": "carry on"})[0], 201)
        # `in-progress` is not implement's outcome, so the entry stays held (R-ISSUE-018).
        self.assertEqual(self.call("PATCH", f"{self.B}/issues/{n}", {"label": "in-progress"}, run=run)[0], 200)
        self.assertEqual(self.call("POST", f"{self.B}/queue/cancel", {"issue": n})[0], 200)

    def test_a_batch_with_one_held_member_is_refused_whole_over_http(self):
        # R-ISSUE-016: "the same two refusals occur through the HTTP API" — the batch one too.
        a, b, c = (self._ready_issue(f"Batch {x}") for x in "ABC")
        run = self.call("POST", f"{self.B}/queue", {"issues": [b], "action": "implement"})[1]["run"]
        self.assertEqual(self.call("POST", f"{self.B}/queue/{b}/start", {"run": run})[0], 200)
        status, body = self.call("POST", f"{self.B}/queue", {"issues": [a, b, c], "action": "implement"})
        self.assertEqual(status, 422)
        self.assertIn(f"issue {b}", body["message"])
        self.assertIn(run, body["message"])
        self.assertIn("no issue in this batch was queued", body["message"])
        active = self.call("GET", f"{self.B}/queue?state=active")[1]["entries"]
        self.assertNotIn(a, [e["issue"] for e in active])
        self.assertNotIn(c, [e["issue"] for e in active])
        self.assertEqual(self.call("POST", f"{self.B}/queue/cancel", {"run": run})[0], 200)

    def test_http_queue_matches_the_api_directly(self):
        self.assertEqual(self.call("GET", f"{self.B}/queue")[1], self.direct(api.queue))
        self.assertEqual(self.call("GET", f"{self.B}/queue/resume")[1], self.direct(api.resume))

    def test_unknown_queue_routes_are_404(self):
        for method, path in (("GET", f"{self.B}/queue/1/start"), ("POST", f"{self.B}/queue/resume"),
                             ("GET", f"{self.B}/queue/cancel"), ("GET", f"{self.B}/issues/resume"),
                             ("POST", f"{self.B}/issues/1/start")):
            self.assertEqual(self.call(method, path, {} if method == "POST" else None)[0], 404,
                             f"{method} {path}")


if __name__ == "__main__":
    unittest.main()


class ShutdownTest(unittest.TestCase):
    """The server must exit cleanly when its launcher goes away.

    It used to abort (SIGABRT, a macOS crash report, and a supervisor that read the exit
    as a failure and restarted it): the thread watching stdin blocked inside
    `sys.stdin.buffer.read()`, holding that stream's lock, and finalising stdin at exit
    could not acquire it. Request threads were daemons for the same class of reason.
    """

    def _launch(self, tmp: Path):
        cfg = tmp / "cfg.json"
        cfg.write_text(json.dumps({"issues": {"db": str(tmp / "issues.sqlite"),
                                              "worktrees": str(tmp / "worktrees")}}))
        ws = tmp / "workspaces.json"
        ws.write_text(json.dumps({"version": 1, "workspaces": []}))
        env = {**os.environ, "VG_CONFIG": str(cfg), "PYTHONPATH": str(PYROOT)}
        proc = subprocess.Popen(
            [sys.executable, "-m", "specitout.issues.server", "--port", "0", "--token-stdin",
             "--workspaces", str(ws)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
        proc.stdin.write(TOKEN + "\n")
        proc.stdin.flush()
        ready = json.loads(proc.stdout.readline())
        return proc, int(ready["url"].rsplit(":", 1)[1])

    def test_closing_the_launchers_stdin_exits_zero(self):
        tmp = Path(tempfile.mkdtemp(prefix="sio-shutdown-"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        proc, _ = self._launch(tmp)
        proc.stdin.close()
        self.assertEqual(proc.wait(timeout=20), 0, "server did not exit cleanly when stdin closed")

    def test_it_exits_cleanly_after_serving_a_request(self):
        tmp = Path(tempfile.mkdtemp(prefix="sio-shutdown-"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        proc, port = self._launch(tmp)
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        conn.request("GET", "/healthz", headers={"Authorization": f"Bearer {TOKEN}",
                                                 "X-SpecItOut-Actor": "human:test",
                                                 "Host": f"127.0.0.1:{port}"})
        conn.getresponse().read()
        conn.close()
        proc.stdin.close()
        self.assertEqual(proc.wait(timeout=20), 0, "server aborted at exit after serving a request")

    def test_sigterm_also_exits_zero(self):
        tmp = Path(tempfile.mkdtemp(prefix="sio-shutdown-"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        proc, _ = self._launch(tmp)
        proc.terminate()
        self.assertEqual(proc.wait(timeout=20), 0, "server did not exit cleanly on SIGTERM")
