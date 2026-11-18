"""Telemetry publishing — query and note-creation events to the SpecItOut app.

Governing requirement R-APP-003: the vault system must
behave identically when the app is not running. Properties that must survive any change:

  - Never block the caller before its output is written (callers publish AFTER emit).
  - Every failure is swallowed: refused, timeout, non-2xx, malformed config.
  - NOTHING is written to stdout or stderr. `vg` stdout is parsed as JSON by agents.
  - No retries. Disabled means no socket is opened at all.

The POST runs on a non-daemon thread with a 250 ms timeout, so a short-lived CLI
still delivers the event before the process exits and a dead receiver (refused in ~1 ms on loopback) costs nothing.
"""

from __future__ import annotations

import os
import re
import threading
from datetime import date

from .jscompat import dumps, now_iso, to_number

TIMEOUT_S = 0.25
VG_VERSION = "0.1.0"


def publish_event(cfg, event: dict) -> None:
    """Record a vault event: append it to today's log file, and publish it to the app.

    The two are independent — the log is written whether or not telemetry is enabled or
    the app is listening (R-TEL-005), because the app only sees events while it runs.
    Both carry R-TEL-002's obligations: never raise, never print, never delay the command.
    """
    try:
        body = dumps({"ts": now_iso(), "vgVersion": VG_VERSION, "pid": os.getpid(), **_origin(), **event}).encode("utf-8")
    except Exception:
        return
    _append_log(cfg, body)
    try:
        monitor = (cfg or {}).get("monitor") or {}
        if not monitor.get("enabled"):
            return
        port = to_number(monitor.get("port"))
        if isinstance(port, float) and port.is_integer():
            port = int(port)
        if not isinstance(port, int) or isinstance(port, bool) or port <= 0 or port > 65535:
            return
        threading.Thread(target=_post, args=(port, body), daemon=False).start()
    except Exception:
        pass  # telemetry is never permitted to surface an error into a vault operation


def _origin() -> dict:
    """Which queue run and which Claude Code session the event came from (SpecItOut#44), so
    a search can be tied to the capture that followed it without guessing from timestamps.
    Both are recorded when both are set; each is absent, never empty, when unknown."""
    out = {}
    for key, var in (("runId", "SPECITOUT_RUN"), ("sessionId", "CLAUDE_CODE_SESSION_ID")):
        value = (os.environ.get(var) or "").strip()
        if value:
            out[key] = value
    return out


_LOG_NAME = re.compile(r"^vault-(\d{4})-(\d{2})-(\d{2})\.jsonl$")
_retention_done = False


def _append_log(cfg, body: bytes) -> None:
    """Append one line to <logs.dir>/vault-YYYY-MM-DD.jsonl (local date). Never raises.

    O_APPEND with a single write per line keeps concurrent vg processes from interleaving
    partial lines. Retention runs at most once per process, after the write.
    """
    try:
        logs = (cfg or {}).get("logs") or {}
        if not logs.get("enabled") or not logs.get("dir"):
            return
        directory = logs["dir"]
        os.makedirs(directory, exist_ok=True)
        path = os.path.join(directory, f"vault-{date.today().isoformat()}.jsonl")
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, body + b"\n")
        finally:
            os.close(fd)
        _apply_retention(directory, logs.get("retentionDays", 7))
    except Exception:
        pass


def _apply_retention(directory: str, retention_days) -> None:
    """Delete vault-YYYY-MM-DD.jsonl files more than retention_days old (R-TEL-006).

    Age comes from the date in the filename, not the file's mtime, and only files matching
    that exact pattern are ever touched — a mistaken logs.dir cannot delete anything else.
    """
    global _retention_done
    if _retention_done:
        return
    _retention_done = True
    try:
        days = int(retention_days)
    except (TypeError, ValueError):
        return
    if days < 0:
        return
    today = date.today()
    for name in os.listdir(directory):
        m = _LOG_NAME.match(name)
        if not m:
            continue
        try:
            file_date = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        if (today - file_date).days > days:
            try:
                os.remove(os.path.join(directory, name))
            except OSError:
                pass


def _post(port: int, body: bytes) -> None:
    import http.client
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=TIMEOUT_S)
    try:
        conn.request("POST", "/events", body, {"content-type": "application/json",
                                               "content-length": str(len(body))})
        conn.getresponse().read()   # drain and discard; the response never matters
    except Exception:
        pass
    finally:
        conn.close()   # also on refusal/timeout, or the socket leaks


def query_event(command, args=None, query_string=None, results=None, duration_ms=None,
                hubs_skipped=None, match=None) -> dict:
    """`via` fields and `hubsSkipped` are what `vg curation` reads back from the log: which
    link brought each expanded note in, and which hubs were left out. `match` carries the
    search-pass fields (collect_match). All are optional additions to the wire format, so an
    older receiver ignores them."""
    results = results or []
    event = {
        "event": "query",
        "command": command,
        "arguments": args if args is not None else {},
        "queryString": query_string,
        "resultCount": len(results),
        "results": [_result_entry(r) for r in results],
        "durationMs": duration_ms,
    }
    if hubs_skipped:
        event["hubsSkipped"] = list(hubs_skipped)
    if match:
        event.update(match)
    return event


_MATCH_MODES = {"all terms": "all", "any term": "any"}


def take_log_only(result):
    """Remove and return a result's log-only fields (query.LOG_ONLY), so they reach the
    query event but never stdout or an HTTP response."""
    if isinstance(result, dict):
        found = result.pop("_log", None)
        if isinstance(found, dict):
            return found
    return {}


def collect_match(result, log_only=None) -> dict:
    """The search-pass fields of a search or context result, for the log.

    `matchMode` (SpecItOut#52) says which pass answered: `all` (every term matched) or `any`
    (the AND pass found nothing and the OR fallback answered, so the hits may share a single
    word with the question). Absent when nothing matched, since then no pass answered.
    `matchesTotal` / `matchesReturned` (SpecItOut#44): the in-scope matches before truncation
    to --limit, and how many were returned (for context, the seeds)."""
    if not isinstance(result, dict):
        return {}
    out = {}
    hits = result.get("results") if isinstance(result.get("results"), list) else result.get("matches")
    mode = _MATCH_MODES.get(result.get("match_mode"))
    if mode and hits:
        out["matchMode"] = mode
    for key in ("matchesTotal", "matchesReturned"):
        if isinstance((log_only or {}).get(key), int):
            out[key] = log_only[key]
    return out


def _result_entry(r: dict) -> dict:
    entry = {
        "path": r.get("path"),
        "title": r.get("title"),
        "score": r.get("score"),
        "depth": r.get("depth") if r.get("depth") is not None else 0,
    }
    via = r.get("via")
    if isinstance(via, str) and via.endswith("-->") and " --" in via:
        # neighborhood writes "<src> --<rel>-->"; split from the right, since a path may
        # contain " --" but a relation name never does.
        src, _, rel = via[:-3].rpartition(" --")
        entry["viaPath"], entry["viaRel"] = src, rel
    return entry


def should_log_query(result) -> bool:
    """A query that ran is logged; an error is not — except a refusal for an unknown keyword
    (R-VAULT-006) or project, which is logged with zero results so curation still sees the attempt.
    The query-log tables record exactly the same set (VP-12)."""
    if not isinstance(result, dict) or "error" not in result:
        return isinstance(result, dict)
    return "nearest" in result and str(result.get("error", "")).startswith(("unknown keyword", "unknown project"))


def collect_hubs_skipped(result) -> list:
    if not isinstance(result, dict):
        return []
    found = result.get("hubs_skipped")
    return found if isinstance(found, list) else []


def collect_results(result) -> list:
    """Flatten a read command's result into the viewer's note list (one implementation,
    shared by the CLI and the server). findPath's bare-string `path` entries are
    normalised with the hop index as depth."""
    if not isinstance(result, dict):
        return []
    if isinstance(result.get("results"), list):
        return result["results"]
    if isinstance(result.get("matches"), list):
        seen = {m.get("path") for m in result["matches"]}
        graph = result.get("graph") if isinstance(result.get("graph"), dict) else {}
        nodes = graph.get("nodes") if isinstance(graph.get("nodes"), list) else []
        return [*result["matches"], *(n for n in nodes if n.get("path") not in seen)]
    if isinstance(result.get("nodes"), list):
        return result["nodes"]
    if isinstance(result.get("routes"), list):
        # route: the sources at depth 0, then every step at its hop count.
        out = [{"path": p, "title": None, "score": None, "depth": 0} for p in result.get("sources") or []]
        for r in result["routes"]:
            chain, rels = r.get("path") or [], r.get("rels") or []
            for i in range(1, len(chain)):
                out.append({"path": chain[i], "title": None, "score": None, "depth": i,
                            "via": f"{chain[i-1]} --{rels[i-1] if i-1 < len(rels) else ''}-->"})
        return out
    if isinstance(result.get("path"), list):
        return [{"path": e, "title": None, "score": None, "depth": i} if isinstance(e, str) else e
                for i, e in enumerate(result["path"])]
    return []


def note_created_event(command, result) -> dict:
    result = result or {}
    return {
        "event": "note_created",
        "command": command,
        "path": result.get("path"),
        "noteType": result.get("type"),
        "title": result.get("title"),
        "linkCount": result.get("links") if result.get("links") is not None else 0,
        "backlinked": result.get("backlinked") if result.get("backlinked") is not None else [],
    }
