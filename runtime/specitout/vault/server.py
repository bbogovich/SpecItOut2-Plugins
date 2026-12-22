"""Local HTTP API (`vg serve`).

The CLI hosts; the app connects (the opposite direction from telemetry). Loopback only:
the vault contains employer-adjacent material and there is no remote surface to protect
with authentication. Served read queries publish telemetry tagged `via: "serve"`, after
the response is written.
"""

from __future__ import annotations

import json
import signal
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

from .capture import append_daily_log, capture_memory, capture_note, capture_troubleshooting, link_notes
from .db import open_db
from .indexer import index_vault
from .jscompat import UNDEF, dumps, is_finite_number, now_ms, to_number, truthy
from .query import (
    context, doctor, find_path, list_area, list_recent, list_tags, neighborhood, node_detail,
    read_note, route, search, stats,
)
from .semantics import NOTE_TYPES, RELATIONS, rel_groups
from .telemetry import (
    collect_hubs_skipped, collect_match, collect_results, publish_event, query_event, should_log_query,
    take_log_only,
)

SERVED_QUERIES = {"/context": "context", "/search": "search", "/neighborhood": "neighborhood", "/path": "path",
                  "/route": "route"}
MAX_BODY = 2_000_000


def start_server(cfg, port=None, host=None):
    port = port if port is not None else cfg["port"]
    host = host if host is not None and host is not True else "127.0.0.1"

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *args):  # stdout/stderr stay clean
            pass

        def _handle(self, method):
            started = now_ms()
            try:
                parts = urlsplit(self.path)
            except ValueError:
                return self._send(400, {"error": "Malformed URL"})
            pathname = parts.path or "/"
            try:
                body = self._read_body() if method == "POST" else {}
                result = _route(cfg, method, pathname, parts.query, body)
                if result is None:
                    return self._send(404, {"error": f"No route for {method} {pathname}"})
                log_only = take_log_only(result)
                self._send(422 if isinstance(result, dict) and truthy(result.get("error")) else 200,
                           result, now_ms() - started)
                _publish_query(cfg, pathname, parts.query, result, now_ms() - started, log_only)
            except Exception as err:
                self._send(500, {"error": str(err)}, now_ms() - started)

        def _read_body(self):
            length = int(self.headers.get("content-length") or 0)
            if length > MAX_BODY:
                raise ValueError("Request body too large")
            text = self.rfile.read(length).decode("utf-8", errors="replace").strip() if length else ""
            if not text:
                return {}
            try:
                return json.loads(text)
            except ValueError as err:
                raise ValueError(f"Invalid JSON body: {err}") from err

        def _send(self, status, payload, elapsed=None):
            data = dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("content-type", "application/json; charset=utf-8")
            self.send_header("content-length", str(len(data)))
            if elapsed is not None:
                self.send_header("x-elapsed-ms", str(elapsed))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self._handle("GET")

        def do_POST(self):
            self._handle("POST")

        def do_PUT(self):
            self._handle("PUT")

        def do_DELETE(self):
            self._handle("DELETE")

        def do_PATCH(self):
            self._handle("PATCH")

    server = ThreadingHTTPServer((host, int(port)), Handler)
    server.daemon_threads = True
    sys.stdout.write(dumps({"event": "listening", "url": f"http://{host}:{port}",
                            "vault": cfg["vault"], "db": cfg["db"]}) + "\n")
    sys.stdout.flush()

    def stop(*_):
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    server.serve_forever()
    server.server_close()
    sys.exit(0)


def _publish_query(cfg, pathname, query, result, duration_ms, log_only=None):
    try:
        if not should_log_query(result):
            return
        command = SERVED_QUERIES.get(pathname)
        if not command:
            return
        args = dict(parse_qsl(query, keep_blank_values=True))
        publish_event(cfg, query_event(command, {**args, "via": "serve"},
                                       f"GET {pathname}{'?' + query if query else ''} (vg serve)",
                                       collect_results(result), duration_ms,
                                       collect_hubs_skipped(result), collect_match(result, log_only)))
    except Exception:
        pass  # telemetry must never affect a served request (R-APP-003)


def _route(cfg, method, pathname, query, body):
    q = dict(parse_qsl(query, keep_blank_values=True))

    def arg(k):
        # An absent query parameter is JS `undefined` (prints as "undefined"), not null.
        return q[k] if k in q else UNDEF

    def num(v, d=None):
        return to_number(v) if v is not None else d

    def finite_num(v):
        # `seeds` is overloaded: a count for /context, a CSV of paths for /neighborhood.
        # A non-finite value must fall back rather than poison the count with NaN.
        if v is None:
            return None
        n = to_number(v)
        return n if is_finite_number(n) else None

    min_rel = q.get("minRelevance") if q.get("minRelevance") is not None else q.get("min_relevance")
    opts = {
        "limit": num(q.get("limit")),
        "depth": num(q.get("depth")),
        "rel": q.get("rel"),
        "type": q.get("type"),
        "project": q.get("project"),
        "projectStrict": q.get("project_strict") == "true",
        "area": q.get("area"),
        "tag": q.get("tag"),
        "status": q.get("status"),
        "section": q.get("section"),
        "typedOnly": q.get("typed_only") == "true",
        "includeHubs": q.get("include_hubs") == "true",
        "includeExcluded": q.get("include_excluded") == "true",
        "exclude": cfg["exclude"],
        "dailyDir": cfg["dailyDir"],
        # Scoping must match the CLI option for option: the app replays logged queries
        # (R-MON-003), and a served query that silently dropped --keyword was unscoped.
        "keyword": q.get("keyword"),
        "includeDaily": q.get("include_daily") == "true",
        "hopDecay": finite_num(q.get("hop_decay")),
        "keywordExpand": False if q.get("keyword_expand") in ("off", "false", "0") else UNDEF,
        "direction": q.get("direction"),
        "skip": q.get("skip"),
        "fromKeyword": q.get("from_keyword"),
        "toKeyword": q.get("to_keyword"),
        "minStrength": finite_num(q.get("min_strength")),
        "minLink": finite_num(q.get("min_link")),
        "viaKeyword": q.get("via_keyword"),
        "includeStale": q.get("include_stale") == "true",
        "minRelevance": finite_num(min_rel),
        "seeds": finite_num(q.get("seeds")),
        "raw": q.get("raw") == "true",
    }

    def read(fn):
        db = open_db(cfg["db"], readonly=True, create=False)
        try:
            return fn(db)
        finally:
            db.close()

    if method == "GET":
        if pathname == "/health":
            return {"ok": True, "vault": cfg["vault"], "db": cfg["db"]}
        if pathname == "/context":
            return read(lambda db: context(db, arg("q"), opts))
        if pathname == "/search":
            return read(lambda db: search(db, arg("q"), opts))
        if pathname == "/node":
            return read(lambda db: node_detail(db, arg("path")))
        if pathname == "/neighborhood":
            seeds_raw = q.get("seeds") if q.get("seeds") is not None else (q.get("path") or "")
            return read(lambda db: neighborhood(db, [s for s in seeds_raw.split(",") if s], opts))
        if pathname == "/route":
            return read(lambda db: route(db, q.get("from"), q.get("to"), opts))
        if pathname == "/path":
            return read(lambda db: find_path(db, arg("src"), arg("dst"), {"maxHops": num(q.get("depth"), 6)}))
        if pathname == "/tags":
            return read(lambda db: list_tags(db, arg("tag"), opts))
        if pathname == "/area":
            return read(lambda db: list_area(db, arg("area"), opts))
        if pathname == "/recent":
            return read(lambda db: list_recent(db, opts))
        if pathname == "/read":
            return read(lambda db: read_note(db, cfg, arg("path"), opts))
        if pathname == "/tree":
            from .inspection import tree
            return read(lambda db: tree(db, cfg))
        if pathname == "/stats":
            return read(stats)
        if pathname == "/doctor":
            return read(lambda db: doctor(db, opts))
        if pathname == "/vocab":
            return {"relations": RELATIONS, "groups": rel_groups(), "note_types": NOTE_TYPES}
        if pathname == "/config":
            return dict(cfg)
        return None

    if method == "POST":
        body = body if isinstance(body, dict) else {}
        if pathname == "/capture":
            return capture_note(cfg, body)
        if pathname == "/memory":
            return capture_memory(cfg, body)
        if pathname == "/trouble":
            return capture_troubleshooting(cfg, body)
        if pathname == "/log":
            return append_daily_log(cfg, body.get("entry"), body)
        if pathname == "/link":
            return link_notes(cfg, body.get("path"), body.get("links") or [], replace=bool(body.get("replace")),
                              backlink=body.get("backlink") is not False,
                              allow_dangling=bool(body.get("allow_dangling")))
        if pathname == "/edit":
            from .edit import compose_from_json, edit_note
            return edit_note(cfg, body.get("path"),
                             compose_from_json(body.get("front_matter") or {}, body.get("body")),
                             body.get("expect"), backlink=body.get("backlink") is not False)
        if pathname == "/index":
            return index_vault(cfg, full=bool(body.get("full")), paths=body.get("paths"))
        return None
    return None
