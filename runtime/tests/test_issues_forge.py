"""GitHub and Gitea backends against a STUB server (http.server).

These verify request and response shapes only. Nothing here has touched github.com or a
real Gitea instance — the forge backends are UNVERIFIED against live servers.

Run: cd python && python3 -m unittest tests.test_issues_forge -v
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from specitout.config import load_config  # noqa: E402
from specitout.issues import api  # noqa: E402
from specitout.issues.forge import embed_meta, strip_meta  # noqa: E402
from specitout.issues import model  # noqa: E402
from specitout.issues.model import IssueError  # noqa: E402


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


class Forge:
    """In-memory forge state plus a recorder of every request received."""

    def __init__(self, kind):
        self.kind = kind
        self.requests = []
        self.created_labels = []
        self.labels = {"triage": 1, "ready": 2, "approved": 3, "ui": 4, "in-progress": 5,
                       "feedback-provided": 6, "under-review": 7}
        self.issues = {
            1: {"number": 1, "title": "Crash on launch", "state": "open", "state_reason": None,
                "body": embed_meta("It crashes.", {"type": "bug", "spec-refs": ["app/app-shell.md#r-app-004"],
                                                   "actor": "agent:claude"}),
                "labels": [{"name": "triage"}], "assignees": [], "milestone": None, "locked": False,
                "user": {"login": "brian"}, "created_at": "2026-09-01T10:00:00Z",
                "updated_at": "2026-09-02T10:00:00.123Z", "closed_at": None, "html_url": "http://forge/1"},
            2: {"number": 2, "title": "A pull request", "state": "open", "body": "",
                "pull_request": {"url": "x"}, "labels": [], "user": {"login": "brian"},
                "created_at": "2026-09-01T10:00:00Z", "updated_at": "2026-09-01T10:00:00Z"},
        }
        self.comments = {1: [
            {"id": 501, "body": "Reproduced.", "user": {"login": "brian"},
             "created_at": "2026-09-01T11:00:00Z", "updated_at": "2026-09-01T11:00:00Z"},
            {"id": 502, "body": embed_meta("Diagnosed.", {"actor": "agent:claude"}), "user": {"login": "bot"},
             "created_at": "2026-09-01T12:00:00Z", "updated_at": "2026-09-01T12:00:00Z"}]}
        self.next_number = 3
        self.next_comment = 600
        self.down = False            # True: every request fails, as a stopped forge does
        self.login = "tokenuser"     # the account the token writes as
        self.label_events = {}       # issue -> [(label, login)], oldest first
        self.clock = 0

    def tick(self) -> str:
        """A later timestamp each call: a real forge moves `updated_at` on every change to an
        issue, including a new comment, and two-way sync relies on that to skip unchanged ones."""
        self.clock += 1
        return f"2026-09-21T{self.clock // 3600:02d}:{self.clock // 60 % 60:02d}:{self.clock % 60:02d}Z"

    def add_comment(self, n, body, login="brian"):
        """A comment made on the forge's own interface."""
        c = {"id": self.next_comment, "body": body, "user": {"login": login},
             "created_at": self.tick(), "updated_at": self.tick()}
        self.next_comment += 1
        self.comments.setdefault(n, []).append(c)
        self.issues[n]["updated_at"] = self.tick()
        return c

    def handler(forge):
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _body(self):
                n = int(self.headers.get("Content-Length") or 0)
                return json.loads(self.rfile.read(n)) if n else None

            def _send(self, code, obj=None, link=None):
                # Real GitHub and Gitea issue objects carry a `comments` count; the
                # client relies on it (a bug cannot pass diagnosis without one), so the
                # stub must report it rather than omit it.
                def with_count(o):
                    if isinstance(o, dict) and "number" in o and "pull_request" not in o:
                        return {**o, "comments": len(forge.comments.get(o["number"], []))}
                    return o
                obj = [with_count(o) for o in obj] if isinstance(obj, list) else with_count(obj)
                raw = json.dumps(obj).encode() if obj is not None else b""
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                if link:
                    self.send_header("Link", link)
                self.end_headers()
                self.wfile.write(raw)

            def _route(self, method):
                u = urlparse(self.path)
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                body = self._body() if method in ("POST", "PATCH", "PUT") else None
                forge.requests.append({"method": method, "path": u.path, "query": q, "body": body,
                                       "auth": self.headers.get("Authorization")})
                if forge.down:
                    return self._send(503, {"message": "forge is down"})
                p = u.path.removeprefix("/api/v1")
                if p == "/user" and method == "GET":
                    return self._send(200, {"login": forge.login})
                parts = p.strip("/").split("/")
                if parts[:3] != ["repos", "acme", "widgets"]:
                    return self._send(404, {"message": "not found"})
                rest = parts[3:]
                page = int(q.get("page", 1))
                if rest == ["issues"] and method == "GET":
                    items = sorted(forge.issues.values(), key=lambda i: i["number"])
                    if forge.kind == "github":   # two pages, driven by the Link header
                        chunk = items[:1] if page == 1 else items[1:]
                        link = '<http://x?page=2>; rel="next"' if page == 1 else None
                        return self._send(200, chunk, link)
                    return self._send(200, items if page == 1 else [])
                if rest == ["issues"] and method == "POST":
                    n = forge.next_number
                    forge.next_number += 1
                    labels = body.get("labels", [])
                    names = [k for k, v in forge.labels.items() if v in labels] if forge.kind == "gitea" else labels
                    forge.issues[n] = {"number": n, "title": body["title"], "body": body.get("body", ""),
                                       "state": "open", "labels": [{"name": x} for x in names], "assignees": [],
                                       "user": {"login": "tokenuser"}, "created_at": "2026-09-21T00:00:00Z",
                                       "updated_at": "2026-09-21T00:00:00Z", "html_url": f"http://forge/{n}"}
                    return self._send(201, forge.issues[n])
                if rest == ["labels"] and method == "POST":
                    name = body["name"]
                    forge.created_labels.append({"name": name, "color": body.get("color"),
                                                 "description": body.get("description")})
                    forge.labels[name] = max(forge.labels.values() or [0]) + 1
                    return self._send(201, {"id": forge.labels[name], "name": name})
                if rest == ["labels"] and method == "GET":
                    return self._send(200, [{"id": v, "name": k} for k, v in forge.labels.items()] if page == 1 else [])
                if len(rest) >= 2 and rest[0] == "issues" and rest[1].isdigit():
                    n = int(rest[1])
                    iss = forge.issues.get(n)
                    if iss is None:
                        return self._send(404, {"message": "no issue"})
                    if rest[2:] == [] and method == "GET":
                        return self._send(200, iss)
                    if rest[2:] == [] and method == "PATCH":
                        if "assignees" in body:
                            body = {**body, "assignees": [{"login": a} for a in body["assignees"]]}
                        iss.update({k: v for k, v in body.items()})
                        iss["updated_at"] = forge.tick()
                        return self._send(200, iss)
                    if rest[2:] == ["comments"] and method == "GET":
                        return self._send(200, forge.comments.get(n, []) if page == 1 else [])
                    if rest[2:] == ["comments"] and method == "POST":
                        c = forge.add_comment(n, body["body"], login=forge.login)
                        return self._send(201, c)
                    if rest[2:] in (["timeline"], ["events"]) and method == "GET":
                        items = [({"type": "label", "label": {"name": lab}, "body": "1", "user": {"login": who}}
                                  if forge.kind == "gitea" else
                                  {"event": "labeled", "label": {"name": lab}, "actor": {"login": who}})
                                 for lab, who in forge.label_events.get(n, [])]
                        return self._send(200, items if page == 1 else [])
                    if rest[2:] == ["labels"] and method == "PUT":
                        vals = body["labels"]
                        names = [k for k, v in forge.labels.items() if v in vals] if forge.kind == "gitea" else vals
                        iss["labels"] = [{"name": x} for x in names]
                        iss["updated_at"] = forge.tick()
                        return self._send(200, iss["labels"])
                return self._send(404, {"message": "no route"})

            def do_GET(self): self._route("GET")          # noqa: E704
            def do_POST(self): self._route("POST")        # noqa: E704
            def do_PATCH(self): self._route("PATCH")      # noqa: E704
            def do_PUT(self): self._route("PUT")          # noqa: E704
        return H


class ForgeBase:
    kind = ""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sio-forge-"))
        self.forge = Forge(self.kind)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self.forge.handler())
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{self.server.server_address[1]}" + ("/api/v1" if self.kind == "gitea" else "")
        self.proj = self.tmp / "proj"
        self.proj.mkdir()
        git(self.proj, "init", "-q", "-b", "main")
        git(self.proj, "config", "user.email", "t@example.com")
        git(self.proj, "config", "user.name", "Test")
        (self.proj / ".specitout").mkdir()
        (self.proj / ".specitout" / "sdd.json").write_text(json.dumps({
            "forge": self.kind, "owner": "acme", "repo": "widgets", "project": "Widgets", "kind": "implementation",
            self.kind: {"apiBase": base, "tokenEnv": "SIO_TEST_TOKEN"}}))
        git(self.proj, "add", "-A")
        git(self.proj, "commit", "-q", "-m", "init")
        (self.tmp / "cfg.json").write_text(json.dumps({"issues": {
            "db": str(self.tmp / "s" / "issues.sqlite"), "worktrees": str(self.tmp / "s" / "wt")}}))
        self.saved = {k: os.environ.get(k) for k in ("VG_CONFIG", "SIO_TEST_TOKEN", "SPECITOUT_NO_CLI_TOKEN", "PATH")}
        os.environ["VG_CONFIG"] = str(self.tmp / "cfg.json")
        os.environ["SIO_TEST_TOKEN"] = "secret-token"
        os.environ["SPECITOUT_NO_CLI_TOKEN"] = "1"          # never the developer's real gh or gt account
        self.ctx = api.Context(load_config(), workspaces_path=self.tmp / "none.json")
        self.P = str(self.proj)

    def tearDown(self):
        self.ctx.close()
        self.server.shutdown()
        self.server.server_close()
        for k, v in self.saved.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def wt(self):
        return self.ctx.store(self.ctx.project(self.P)).dir

    def test_sync_writes_read_only_history_and_excludes_pull_requests(self):
        out = api.sync(self.ctx, project=self.P)
        self.assertEqual(out["synced"][0]["issues"], 1, "the pull request must not become an issue")
        text = (self.wt() / "issue-00001.md").read_text()
        for field in (f"forge: {self.kind}", "forge-number: 1", "forge-url: http://forge/1",
                      "type: bug", "created-by: agent:claude", "modified: 2026-09-02T10:00:00Z"):
            self.assertIn(field, text)
        self.assertNotIn("specitout:", text, "the metadata comment is stripped from the body")
        self.assertEqual(sorted(p.name for p in self.wt().glob("issue-00001-*.md")),
                         ["issue-00001-01.md", "issue-00001-02.md"])
        second = (self.wt() / "issue-00001-02.md").read_text()
        self.assertIn("created-by: agent:claude", second)
        self.assertIn("forge-id: \"502\"", second)
        s = api.show(self.ctx, project=self.P, n=1, full=True)
        self.assertEqual(s["spec_refs"], ["app/app-shell.md#r-app-004"])
        self.assertEqual([c["created_by"] for c in s["thread"]], ["human:brian", "agent:claude"])

    def test_resync_keeps_comment_numbers_and_history(self):
        api.sync(self.ctx, project=self.P)
        del self.forge.comments[1][0]          # comment deleted on the forge
        self.forge.add_comment(1, "Later.")
        out = api.sync(self.ctx, project=self.P)
        self.assertIn({"id": 1, "comments_pulled": 1, "deleted_on_forge": [1]},
                      out["synced"][0]["details"], "a comment deleted on the forge is reported")
        names = sorted(p.name for p in self.wt().glob("issue-00001-*.md"))
        self.assertEqual(names, ["issue-00001-01.md", "issue-00001-02.md", "issue-00001-03.md"],
                         "a deleted forge comment stays in history; the new one gets the next number")
        self.assertIn("Later.", (self.wt() / "issue-00001-03.md").read_text())

    def test_comments_sharing_a_timestamp_are_ordered_by_numeric_id(self):
        # SpecItOut#56: forge ids sorted as strings put "100" before "9"; a migration posts a
        # thread in one second, so the id is the only order. Order is numeric, never lexical
        # (app/formats/local-issue-format.md, File naming).
        ts = "2026-09-01T11:00:00Z"
        self.forge.comments[1] = [
            {"id": cid, "body": f"comment {cid}", "user": {"login": "brian"},
             "created_at": ts, "updated_at": ts} for cid in (100, 9, 10)]
        api.sync(self.ctx, project=self.P)
        bodies = [(self.wt() / f"issue-00001-0{c}.md").read_text() for c in (1, 2, 3)]
        for body, cid in zip(bodies, ("9", "10", "100")):
            self.assertIn(f"forge-id: \"{cid}\"", body)
            self.assertIn(f"comment {cid}", body)
        thread = api.show(self.ctx, project=self.P, n=1, full=True)["thread"]
        self.assertEqual([c["body"].strip() for c in thread], ["comment 9", "comment 10", "comment 100"])

    def test_sync_twice_without_changes_makes_no_commit(self):
        api.sync(self.ctx, project=self.P)
        before = git(self.proj, "rev-parse", "issues")
        api.sync(self.ctx, project=self.P)
        self.assertEqual(git(self.proj, "rev-parse", "issues"), before)

    def test_create_embeds_metadata_and_refreshes_history(self):
        out = api.create(self.ctx, project=self.P, title="Add export", issue_type="feature",
                         spec_refs=["app/workspaces.md"], body="Please.", actor="agent:claude")
        self.assertEqual(out["created"]["id"], 3)
        post = [r for r in self.forge.requests if r["method"] == "POST" and r["path"].endswith("/issues")][0]
        _, meta = strip_meta(post["body"]["body"])
        # Only what is set once at creation rides in the body (R-ISSUE-024) ...
        self.assertEqual(meta, {"type": "feature", "actor": "agent:claude"})
        # ... and the spec references follow in a metadata comment.
        from specitout.issues.sync import parse_metadata
        posted = [parse_metadata(strip_meta(c["body"])[0]) for c in self.forge.comments[3]]
        self.assertEqual([p["spec-refs"] for p in posted if p], [["app/workspaces.md"]])
        expected = ["under-review"] if self.kind == "github" else [7]
        self.assertEqual(post["body"]["labels"], expected)
        self.assertTrue((self.wt() / "issue-00003.md").exists(), "branch history refreshed after the write")
        self.assertNotIn("sync", api.show(self.ctx, project=self.P, n=3), "nothing left pending")

    def test_comment_carries_actor_metadata(self):
        api.sync(self.ctx, project=self.P)
        api.comment(self.ctx, project=self.P, n=1, body="From the client.", actor="agent:claude")
        post = [r for r in self.forge.requests if r["method"] == "POST" and r["path"].endswith("/comments")][0]
        self.assertEqual(strip_meta(post["body"]["body"])[1]["actor"], "agent:claude")
        self.assertEqual(api.comments(self.ctx, project=self.P, n=1)["comments"][-1]["created_by"], "agent:claude")

    def test_approval_gate_enforced_before_any_request(self):
        api.sync(self.ctx, project=self.P)
        n_before = len(self.forge.requests)
        with self.assertRaisesRegex(IssueError, "only be applied by a human"):
            api.label(self.ctx, project=self.P, n=1, set_label="approved", actor="agent:claude")
        writes = [r for r in self.forge.requests[n_before:] if r["method"] != "GET"]
        self.assertEqual(writes, [], "a refused label must never reach the forge")

    def test_label_set_replaces_lifecycle(self):
        api.sync(self.ctx, project=self.P)
        api.label(self.ctx, project=self.P, n=1, set_label="ready", add=["ui"], actor="agent:claude")
        put = [r for r in self.forge.requests if r["method"] == "PUT"][-1]
        expected = ["ready", "ui"] if self.kind == "github" else [2, 4]
        self.assertEqual(put["body"]["labels"], expected)
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["labels"], ["ready", "ui"])

    def test_spec_refs_edit_adds_a_metadata_comment_and_leaves_the_body_alone(self):
        api.sync(self.ctx, project=self.P)
        before = self.forge.issues[1]["body"]
        api.edit(self.ctx, project=self.P, n=1, spec_refs=["app/workspaces.md#r-ws-004"], actor="agent:claude")
        from specitout.issues.sync import parse_metadata
        self.assertEqual(self.forge.issues[1]["body"], before, "the forge body is byte-identical")
        meta = parse_metadata(strip_meta(self.forge.comments[1][-1]["body"])[0])
        self.assertEqual(meta["spec-refs"], ["app/workspaces.md#r-ws-004"])

    def test_auth_header_and_missing_token(self):
        api.sync(self.ctx, project=self.P)
        want = "Bearer secret-token" if self.kind == "github" else "token secret-token"
        self.assertTrue(all(r["auth"] == want for r in self.forge.requests))
        os.environ.pop("SIO_TEST_TOKEN")
        # The message must name BOTH routes to a token: the environment variable, and the
        # global config — a forge that just says "no token" leaves the reader guessing
        # which of the two the client actually looks at.
        with self.assertRaisesRegex(IssueError, r"no API token.*SIO_TEST_TOKEN.*--set-token"):
            api.sync(self.ctx, project=self.P)

    def test_a_token_in_the_global_config_is_used_when_the_environment_has_none(self):
        os.environ.pop("SIO_TEST_TOKEN")
        cfg = json.loads((self.tmp / "cfg.json").read_text())
        cfg["tokens"] = {self.kind: "secret-token"}
        (self.tmp / "cfg.json").write_text(json.dumps(cfg))
        self.ctx.close()
        self.ctx = api.Context(load_config(), workspaces_path=self.tmp / "none.json")
        api.sync(self.ctx, project=self.P)          # no exception: the config supplied it
        want = "Bearer secret-token" if self.kind == "github" else "token secret-token"
        self.assertTrue(any(r["auth"] == want for r in self.forge.requests))

    def test_the_forge_cli_token_is_the_last_fallback(self):
        os.environ.pop("SIO_TEST_TOKEN")
        os.environ.pop("SPECITOUT_NO_CLI_TOKEN")
        fake = self.tmp / "bin"
        fake.mkdir()
        cli = "gh" if self.kind == "github" else "gt"
        (fake / cli).write_text("#!/bin/sh\n[ \"$1 $2\" = \"auth token\" ] && echo cli-token\n")
        (fake / cli).chmod(0o755)
        os.environ["PATH"] = f"{fake}:/usr/bin:/bin"
        api.sync(self.ctx, project=self.P)
        want = "Bearer cli-token" if self.kind == "github" else "token cli-token"
        self.assertTrue(any(r["auth"] == want for r in self.forge.requests))

    def test_the_environment_wins_over_the_stored_token(self):
        cfg = json.loads((self.tmp / "cfg.json").read_text())
        cfg["tokens"] = {self.kind: "config-token"}
        (self.tmp / "cfg.json").write_text(json.dumps(cfg))
        os.environ["SIO_TEST_TOKEN"] = "secret-token"
        self.ctx.close()
        self.ctx = api.Context(load_config(), workspaces_path=self.tmp / "none.json")
        api.sync(self.ctx, project=self.P)
        want = "Bearer secret-token" if self.kind == "github" else "token secret-token"
        self.assertTrue(all(r["auth"] == want for r in self.forge.requests),
                        "an exported token must override the stored one")

    def test_reindex_only_needs_no_network(self):
        api.sync(self.ctx, project=self.P)
        before = api.list_issues(self.ctx, project=self.P, state="all")
        self.server.shutdown()
        Path(load_config()["issues"]["db"]).unlink()
        self.ctx.close()
        self.ctx = api.Context(load_config(), workspaces_path=self.tmp / "none.json")
        api.sync(self.ctx, project=self.P, reindex_only=True)
        self.assertEqual(api.list_issues(self.ctx, project=self.P, state="all"), before)


class LabelProvisioningMixin:
    """A forge refuses labels it does not define, and the client stamps a lifecycle label
    on every new issue — so an unprovisioned repository cannot take a single issue."""

    def test_provision_creates_only_what_is_missing(self):
        before = set(self.forge.labels)
        out = api.provision_labels(self.ctx, project=self.P)
        created = set(out["created"])
        self.assertTrue(created, out)
        self.assertEqual(created & before, set(), "an existing label must not be recreated")
        self.assertEqual(set(out["already_present"]), before & set(out["already_present"]))
        # Every lifecycle label of the project's kind now exists on the forge.
        for label in model.KIND_LIFECYCLE["implementation"]:
            self.assertIn(label, self.forge.labels, label)

    def test_provision_is_idempotent(self):
        api.provision_labels(self.ctx, project=self.P)
        again = api.provision_labels(self.ctx, project=self.P)
        self.assertEqual(again["created"], [], again)

    def test_a_dry_run_creates_nothing(self):
        out = api.provision_labels(self.ctx, project=self.P, dry_run=True)
        self.assertTrue(out["created"])
        self.assertEqual(self.forge.created_labels, [])

    def test_lifecycle_labels_are_coloured_by_meaning(self):
        api.provision_labels(self.ctx, project=self.P)
        made = {lab["name"]: lab["color"] for lab in self.forge.created_labels}
        if "verified" in made and "blocked" in made:
            self.assertNotEqual(made["verified"], made["blocked"])
        for name, colour in made.items():
            expected = model.LIFECYCLE_COLOURS.get(name, model.TOPICAL_COLOUR)
            self.assertIn(expected.lstrip("#"), (colour or "").lstrip("#"), name)

    def test_creating_an_issue_names_the_missing_labels_and_the_fix(self):
        self.forge.labels.pop("under-review", None)
        with self.assertRaisesRegex(IssueError, r"does not define: under-review.*labels --provision"):
            api.create(self.ctx, project=self.P, title="x", issue_type="feature",
                       spec_refs=["app/x.md"], actor="agent:claude")


class ForgePriorityMixin:
    """Priority and dependencies have no forge field, so they ride in the hidden metadata
    block — without them a forge-backed project loses grouping, batches and the analyst."""

    def test_priority_and_dependencies_survive_a_round_trip(self):
        api.provision_labels(self.ctx, project=self.P)
        out = api.create(self.ctx, project=self.P, title="Needs order", issue_type="feature",
                         spec_refs=["app/x.md"], priority="critical", depends_on=["2"],
                         actor="agent:claude")
        n = out["created"]["id"]
        api.sync(self.ctx, project=self.P)
        shown = api.show(self.ctx, project=self.P, n=n)
        self.assertEqual(shown["priority"], "critical")
        self.assertEqual(shown["depends_on"], ["Widgets#2"])

    def test_priority_can_be_edited_on_a_forge_project(self):
        api.provision_labels(self.ctx, project=self.P)
        api.sync(self.ctx, project=self.P)
        api.edit(self.ctx, project=self.P, n=1, priority="low", actor="agent:claude")
        api.sync(self.ctx, project=self.P)
        self.assertEqual(api.show(self.ctx, project=self.P, n=1)["priority"], "low")

    def test_editing_priority_does_not_disturb_the_visible_body(self):
        api.provision_labels(self.ctx, project=self.P)
        api.sync(self.ctx, project=self.P)
        before = api.show(self.ctx, project=self.P, n=1, full=True)["body"]
        api.edit(self.ctx, project=self.P, n=1, priority="high", actor="agent:claude")
        api.sync(self.ctx, project=self.P)
        self.assertEqual(api.show(self.ctx, project=self.P, n=1, full=True)["body"], before)


class TestGitHub(ForgeBase, LabelProvisioningMixin, ForgePriorityMixin, unittest.TestCase):
    kind = "github"

    def test_close_sends_state_reason(self):
        api.sync(self.ctx, project=self.P)
        api.close(self.ctx, project=self.P, n=1, reason="not_planned", actor="human:brian")
        patch = [r for r in self.forge.requests if r["method"] == "PATCH"][-1]
        self.assertEqual(patch["body"], {"state": "closed", "state_reason": "not_planned"})

    def test_pagination_follows_link_header(self):
        api.sync(self.ctx, project=self.P)
        pages = [r["query"].get("page") for r in self.forge.requests
                 if r["method"] == "GET" and r["path"].endswith("/repos/acme/widgets/issues")]
        self.assertEqual(pages, ["1", "2"])


class TestGitea(ForgeBase, LabelProvisioningMixin, ForgePriorityMixin, unittest.TestCase):
    kind = "gitea"

    def test_unknown_label_is_refused_not_silently_dropped(self):
        api.sync(self.ctx, project=self.P)
        with self.assertRaisesRegex(IssueError, "does not define: nonexistent"):
            api.label(self.ctx, project=self.P, n=1, add=["nonexistent"], actor="agent:claude")

    def test_close_records_reason_in_metadata(self):
        api.sync(self.ctx, project=self.P)
        api.close(self.ctx, project=self.P, n=1, reason="not_planned", actor="human:brian")
        patch = [r for r in self.forge.requests if r["method"] == "PATCH"][-1]
        self.assertEqual(patch["body"], {"state": "closed"}, "the body is not rewritten")
        from specitout.issues.sync import parse_metadata
        meta = parse_metadata(strip_meta(self.forge.comments[1][-1]["body"])[0])
        self.assertEqual(meta["state-reason"], "not_planned")
        self.assertIn("state-reason: not_planned", (self.wt() / "issue-00001.md").read_text())


if __name__ == "__main__":
    unittest.main()
