"""GitHub-shaped HTTP API over the issue client (R-ISSUE-007).

The macOS app launches and supervises this process, and the Linux/Windows client reuses it
(R-PORT-002). It contains NO issue logic: every handler calls a `specitout.issues.api`
function, so the HTTP API and the `sio` CLI cannot disagree (R-ISSUE-003).

    python3 -m specitout.issues.server --port 4722 --token <per-launch-token>

A loopback server is reachable from any web page the user visits, so loopback binding alone
is not protection. Every request must pass three checks before it is routed:

  1. Host      — must be 127.0.0.1:<port> or localhost:<port>. Blocks DNS rebinding, where
                 an attacker's hostname is re-pointed at 127.0.0.1.        → 421
  2. Origin    — if present, must be this same loopback origin. Blocks cross-site
                 requests a browser would otherwise send from another page. → 403
  3. Token     — `Authorization: Bearer <token>`, issued per launch by the app, compared in
                 constant time.                                             → 401

Writes also require `X-SpecItOut-Actor` (400 if missing); the client's own enforcement —
`approved` refused for agents, spec references, one lifecycle label — then applies unchanged.
`IssueError` becomes 422 with GitHub's `{"message": ...}` error shape.

Beyond GitHub's shape (spec 1.4.0): GET /labels, GET /issues?anchor_page=, GET /notes?page=,
POST /notes, POST /notes/{id}/promote. Since 1.10.0, the work queue: GET/POST /queue,
GET /queue/resume, POST /queue/cancel, POST /queue/dispatch (1.33.0), POST /queue/{n}/start, POST /queue/{n}/finish —
GitHub has no queue, but the refusals must reach every caller (R-ISSUE-016). Since 1.20.0,
POST /sync takes `pull_only`, and GET /sync reports the last sync's outcome (R-ISSUE-026).

Standard library only; runs on Python 3.9+.
"""

from __future__ import annotations

import argparse
import hmac
import json
import os
import re
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from ..config import load_config
from . import api
from . import model as m

ROUTE = re.compile(r"^/repos/(?P<owner>[^/]+)/(?P<repo>[^/]+)"
                   r"(?:/(?P<kind>issues|sync|labels|notes|queue)"
                   r"(?:/(?P<n>\d+)(?:/(?P<sub>comments|promote|start|finish))?"
                   r"|/(?P<word>resume|cancel|dispatch))?)?/?$")
ACTOR_HEADER = "X-SpecItOut-Actor"
# Identifies the caller as the run holding an issue's queue entry (R-ISSUE-017), the same
# way the actor header identifies who is asking.
RUN_HEADER = "X-SpecItOut-Run"


class HTTPError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def _truthy(v: str | None) -> bool:
    return (v or "").strip().lower() in ("1", "true", "yes")


# How long a shutdown may wait for in-flight requests before exiting anyway.
SHUTDOWN_GRACE_S = 2.0


def make_handler(cfg: dict, token: str, workspaces_path: Path | None):
    class Handler(BaseHTTPRequestHandler):
        server_version = "specitout-issues"
        protocol_version = "HTTP/1.1"

        # ── plumbing ──────────────────────────────────────────────────────────
        def log_message(self, fmt, *args):   # stderr only; stdout carries the ready line
            sys.stderr.write("issues-server: " + (fmt % args) + "\n")

        def _send(self, status: int, obj) -> None:
            raw = json.dumps(obj).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _body(self) -> dict:
            length = int(self.headers.get("Content-Length") or 0)
            if not length:
                return {}
            try:
                data = json.loads(self.rfile.read(length))
            except (ValueError, UnicodeDecodeError) as err:
                raise HTTPError(400, f"request body is not valid JSON: {err}")
            if not isinstance(data, dict):
                raise HTTPError(400, "request body must be a JSON object")
            return data

        # ── security checks, in order ─────────────────────────────────────────
        def _check(self) -> None:
            port = self.server.server_address[1]
            allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
            if (self.headers.get("Host") or "") not in allowed_hosts:
                raise HTTPError(421, "Host not allowed: this API answers only on its loopback address")
            origin = self.headers.get("Origin")
            if origin is not None and origin not in {f"http://{h}" for h in allowed_hosts}:
                raise HTTPError(403, "cross-origin requests are not allowed")
            auth = self.headers.get("Authorization") or ""
            supplied = auth[7:] if auth.startswith("Bearer ") else ""
            if not supplied or not hmac.compare_digest(supplied.encode(), token.encode()):
                raise HTTPError(401, "missing or invalid token")

        def _run(self) -> str | None:
            return (self.headers.get(RUN_HEADER) or "").strip() or None

        def _actor(self) -> str:
            actor = (self.headers.get(ACTOR_HEADER) or "").strip()
            if not actor:
                raise HTTPError(400, f"writes require the {ACTOR_HEADER} header "
                                     "(human:<name> or agent:<name>)")
            return actor

        # ── dispatch ──────────────────────────────────────────────────────────
        def _dispatch(self, method: str) -> None:
            ctx = None
            try:
                self._check()
                url = urlsplit(self.path)
                match = ROUTE.match(url.path)
                if not match or not match.group("kind"):
                    raise HTTPError(404, "not found")
                # One context — and one SQLite connection — per request: connections
                # cannot be shared across the server's threads.
                ctx = api.Context(cfg, workspaces_path=workspaces_path)
                key = self._project_key(ctx, match.group("owner"), match.group("repo"))
                status, result = self._route(ctx, method, match, key, parse_qs(url.query))
                self._send(status, result)
            except HTTPError as err:
                self._send(err.status, {"message": err.message})
            except m.IssueError as err:
                self._send(422, {"message": str(err), **(getattr(err, "details", None) or {})})
            except Exception as err:   # never let a handler bug kill the connection silently
                self.log_message("unhandled error: %r", err)
                self._send(500, {"message": "internal error"})
            finally:
                if ctx is not None:
                    ctx.close()

        def _project_key(self, ctx, owner: str, repo: str) -> str:
            row = ctx.conn.execute("SELECT key FROM projects WHERE owner=? AND repo=?",
                                   (owner, repo)).fetchone()
            if not row:
                raise HTTPError(404, f"unknown repository {owner}/{repo}: the project must be "
                                     "synced with `sio issues sync` before it is served")
            return row["key"]

        def _route(self, ctx, method, match, key, query):
            kind, n, sub = match.group("kind"), match.group("n"), match.group("sub")
            q = lambda name: (query.get(name) or [None])[0]   # noqa: E731
            if kind != "queue" and (match.group("word") or sub in ("start", "finish")):
                raise HTTPError(404, "not found")

            if kind == "sync":
                if n:
                    raise HTTPError(404, "not found")
                if method == "GET":   # the last sync's outcome and counts, no network (R-ISSUE-026)
                    return 200, api.sync_status(ctx, project=key)
                if method != "POST":
                    raise HTTPError(404, "not found")
                body = self._body()
                return 200, api.sync(ctx, project=key, reindex_only=bool(body.get("reindex")),
                                     pull_only=bool(body.get("pull_only")))

            if kind == "labels":
                if method != "GET" or n:
                    raise HTTPError(404, "not found")
                return 200, api.labels(ctx, project=key)

            if kind == "queue":
                return self._queue(ctx, method, key, n, sub, match.group("word"), q)

            if kind == "notes":
                return self._notes(ctx, method, key, n, sub, q)
            if sub not in (None, "comments"):
                raise HTTPError(404, "not found")

            if n is None:
                if method == "GET":
                    labels = [lab for lab in (q("labels") or "").split(",") if lab]
                    if len(labels) > 1:
                        raise HTTPError(422, "only one label filter is supported")
                    return 200, api.list_issues(
                        ctx, project=key, state=q("state") or "open",
                        label=labels[0] if labels else None, issue_type=q("type"),
                        spec_ref=q("spec_ref"), text=q("text"), anchor_page=q("anchor_page"),
                        limit=int(q("per_page") or 200))
                if method == "POST":
                    body, actor = self._body(), self._actor()
                    out = api.create(
                        ctx, project=key, title=body.get("title", ""), issue_type=body.get("type", ""),
                        body=body.get("body") or "", labels=body.get("labels"),
                        spec_refs=body.get("spec_refs"), spec_version=body.get("spec_version"),
                        links=body.get("links"), anchor=body.get("anchor"), actor=actor)
                    return 201, out
                raise HTTPError(404, "not found")

            n = int(n)
            if sub == "comments":
                if method == "GET":
                    return 200, api.comments(ctx, project=key, n=n)
                if method == "POST":
                    body, actor = self._body(), self._actor()
                    return 201, api.comment(ctx, project=key, n=n, body=body.get("body") or "", actor=actor)
                raise HTTPError(404, "not found")

            if method == "GET":
                return 200, api.show(ctx, project=key, n=n, full=_truthy(q("full")))
            if method == "PATCH":
                return 200, self._patch(ctx, key, n, self._body(), self._actor(), self._run())
            raise HTTPError(404, "not found")

        def _queue(self, ctx, method, key, n, sub, word, q):
            """The work queue (R-ISSUE-015..018). Not a GitHub shape — GitHub has no queue —
            but served here for the same reason as everything else: the app must not carry
            its own copy of the rules (R-ISSUE-007, R-ISSUE-016)."""
            if n is None and word is None and sub is None:
                if method == "GET":
                    if _truthy(q("check")):   # R-ISSUE-029, as `sio issues queue --check`
                        return 200, api.queue_check(ctx, project=key, indicator=q("indicator"))
                    return 200, api.queue(ctx, project=key, state=q("state"))
                if method == "POST":
                    body, actor = self._body(), self._actor()
                    plan = bool(body.get("plan"))
                    return 201, api.enqueue(ctx, project=key, ids=body.get("issues") or [],
                                            action=body.get("action") or "", actor=actor,
                                            run=None if plan else (body.get("run") or self._run()),
                                            plan=plan)
            if word == "dispatch" and method == "POST":   # R-ISSUE-030, as `sio issues dispatch`
                body, actor = self._body(), self._actor()
                return 200, api.dispatch(ctx, project=key, ids=body.get("issues") or None,
                                         runs=body.get("runs") or None, actor=actor)
            if word == "resume" and method == "GET":
                return 200, api.resume(ctx, project=key)
            if word == "cancel" and method == "POST":
                body, actor = self._body(), self._actor()
                issue = body.get("issue")
                return 200, api.cancel(ctx, project=key, n=int(issue) if issue is not None else None,
                                       run=body.get("run"), reason=body.get("reason"), actor=actor)
            if n is not None and method == "POST":
                body, actor = self._body(), self._actor()
                if sub == "start":
                    return 200, api.queue_start(ctx, project=key, n=int(n),
                                                run=body.get("run") or "", actor=actor)
                if sub == "finish":
                    return 200, api.queue_finish(ctx, project=key, n=int(n), run=body.get("run") or "",
                                                 result=body.get("result") or "", actor=actor,
                                                 outcome=body.get("outcome") or None)
            raise HTTPError(404, "not found")

        def _notes(self, ctx, method, key, n, sub, q):
            """/notes (GET ?page=, POST) and /notes/{id}/promote (POST). There is no route
            that edits a note: a note is written once (R-DOC-010)."""
            if n is None and sub is None:
                if method == "GET":
                    if not q("page"):
                        raise HTTPError(422, "the page query parameter is required")
                    return 200, api.notes_list(ctx, project=key, page=q("page"))
                if method == "POST":
                    body, actor = self._body(), self._actor()
                    return 201, api.notes_add(ctx, project=key, page=body.get("page"),
                                              anchor=body.get("anchor"), body=body.get("body") or "",
                                              actor=actor)
            if n is not None and sub == "promote" and method == "POST":
                body, actor = self._body(), self._actor()
                return 201, api.notes_promote(ctx, project=key, n=int(n), issue_type=body.get("type") or "",
                                              title=body.get("title") or "", labels=body.get("labels"),
                                              actor=actor)
            raise HTTPError(404, "not found")

        def _patch(self, ctx, key, n, body, actor, run=None):
            """Apply a PATCH as the client's own operations: edit, then label, then state.

            Each is its own mutation (and commit), exactly as the equivalent CLI commands.
            """
            edits = {k: body[k] for k in ("title", "assignees", "milestone", "body",
                                          "spec_refs", "spec_version") if k in body}
            if edits:
                api.edit(ctx, project=key, n=n, actor=actor, run=run, **edits)
            note = {}
            if body.get("label"):
                labelled = api.label(ctx, project=key, n=n, set_label=body["label"], actor=actor, run=run)
                note = {k: labelled[k] for k in ("design_gate",) if k in labelled}   # R-ISSUE-032 C7
            state = body.get("state")
            if state == "closed":
                api.close(ctx, project=key, n=n, reason=body.get("state_reason") or "completed", actor=actor,
                          run=run)
            elif state == "open":
                api.reopen(ctx, project=key, n=n, actor=actor, run=run)
            elif state is not None:
                raise HTTPError(422, "state must be 'open' or 'closed'")
            if not (edits or body.get("label") or state):
                raise HTTPError(422, "nothing to change")
            return {**api.show(ctx, project=key, n=n), **note}

        def do_GET(self):
            self._dispatch("GET")

        def do_POST(self):
            self._dispatch("POST")

        def do_PATCH(self):
            self._dispatch("PATCH")

        def do_PUT(self):
            self._dispatch("PUT")

        def do_DELETE(self):
            self._dispatch("DELETE")

    return Handler


def main(argv=None) -> int:
    cfg = load_config()
    ap = argparse.ArgumentParser(prog="specitout.issues.server")
    ap.add_argument("--port", type=int, default=int(cfg["issues"]["port"]))
    src = ap.add_mutually_exclusive_group(required=True)
    # --token-stdin is what the app uses. A token passed with --token appears in the
    # process list, readable by every local user via `ps`, which defeats its purpose.
    src.add_argument("--token-stdin", action="store_true",
                     help="read the per-launch token from the first line of stdin, then exit when "
                          "stdin closes (so the server dies with the process that launched it)")
    src.add_argument("--token", help="per-launch token on the command line — visible in `ps`; "
                                     "tests and manual use only")
    ap.add_argument("--workspaces", help="workspace store path (default: the app's store)")
    args = ap.parse_args(argv)
    if args.token_stdin:
        args.token = sys.stdin.readline().strip()
    if len(args.token or "") < 16:
        print(json.dumps({"error": "token must be at least 16 characters"}))
        return 2

    server = ThreadingHTTPServer(("127.0.0.1", args.port),
                                 make_handler(cfg, args.token,
                                              Path(args.workspaces) if args.workspaces else None))
    # Request threads are NOT daemons, and server_close() joins them. A daemon thread
    # killed mid-write at interpreter shutdown can be holding a buffered stream's lock,
    # which Python turns into a fatal abort — SIGABRT, a crash report, and a supervisor
    # that sees the exit as a failure and restarts the server.
    server.daemon_threads = False
    server.block_on_close = True

    def stop(*_):
        threading.Thread(target=server.shutdown, daemon=True).start()
        # Shutdown is bounded: joining request threads can block on a client that is
        # holding a keep-alive connection open, and a supervised server that will not
        # die is worse than one that skips its finalisers. os._exit avoids interpreter
        # finalisation entirely, which is where the SIGABRT came from.
        def give_up():
            time.sleep(SHUTDOWN_GRACE_S)
            os._exit(0)
        threading.Thread(target=give_up, daemon=True).start()
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    if args.token_stdin:
        # The launcher keeps our stdin open for as long as it lives. When it exits —
        # cleanly or by crashing — the pipe closes, we read EOF, and shut down. Without
        # this an app crash orphans the server, which keeps holding the port.
        def exit_when_parent_goes():
            # os.read on the raw descriptor, never sys.stdin.buffer.read(): the buffered
            # reader's lock is held for the whole blocking read, and finalising stdin at
            # exit would then abort the interpreter (SIGABRT) instead of exiting cleanly.
            try:
                while os.read(0, 4096):
                    pass
            except OSError:
                pass
            stop()
        threading.Thread(target=exit_when_parent_goes, daemon=True).start()

    port = server.server_address[1]
    print(json.dumps({"event": "listening", "url": f"http://127.0.0.1:{port}"}), flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
