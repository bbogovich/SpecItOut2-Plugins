"""`vg curation` — turn the query logs into work for the vault-curator.

The daily query logs (telemetry.py, R-TEL-005) record, for every expanded note, the link
that brought it in (`viaPath`, `viaRel`) and the hubs each query skipped. Aggregated over
the retention window, that answers the three questions curation needs answered and the
static graph cannot, because they depend on what is actually asked:

- which `relates-to` links carry the most query traffic — retype these first;
- which notes fan out into many results without being labelled as hubs — likely unlabelled
  hubs (tag them `moc`) or topic pages that need their `part-of` children retyped;
- which queries found nothing — vault gaps, or keywords that are missing — and which were
  answered only by the any-term fallback (`matchMode: any`), the gaps that look like hits;
- which queries were reported `--absent` and never followed by a capture (VP-44), from the
  query-log database, where feedback, sessions and captures are.

Read-only: it reads the logs and the index, and writes nothing.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import re
from collections import Counter, defaultdict

from .db import open_db
from .query import safe_json
from .querylog import absent_not_captured, is_compare_actor
from .semantics import is_hub

_LOG = re.compile(r"^vault-(\d{4}-\d{2}-\d{2})\.jsonl$")

# A note that brings this many results into ONE query is behaving like a hub.
FANOUT_MIN = 4
# Queries cited per ranked link or hub.
EXAMPLES = 3
_TEMPLATE_NAMES = frozenset({"readme.md", "index.md", "_index.md", "changelog.md", "todo.md", "overview.md",
                             "handoff.md", "notes.md"})


def _events(log_dir: str, days: int):
    if not log_dir or not os.path.isdir(log_dir):
        return
    cutoff = _dt.date.today() - _dt.timedelta(days=days)
    for name in sorted(os.listdir(log_dir)):
        m = _LOG.match(name)
        if not m or _dt.date.fromisoformat(m.group(1)) < cutoff:
            continue
        with open(os.path.join(log_dir, name), encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue   # a torn or foreign line never stops the report
                if isinstance(event, dict) and event.get("event") == "query":
                    yield event


def _query_text(event) -> str:
    """What was asked, in the asker's words; the log's queryString describes the SQL (VP-12)."""
    args = event.get("arguments") if isinstance(event.get("arguments"), dict) else {}
    text = args.get("question") or args.get("term") or " ".join(str(x) for x in (args.get("seeds") or []))
    scope = ",".join(args["keyword"]) if isinstance(args.get("keyword"), list) else args.get("keyword")
    text = text or event.get("queryString") or ""
    return f"{text} --keyword {scope}" if scope and text else text


def _from_test(event) -> bool:
    return str(event.get("actor") or "").lower().startswith("test")


def _from_serve(event) -> bool:
    args = event.get("arguments")
    return isinstance(args, dict) and args.get("via") == "serve"


def curation_report(cfg: dict, days: int = 7, limit: int = 15, include_serve: bool = False,
                    include_tests: bool = False, include_compare: bool = False) -> dict:
    queries = zero = with_via = any_term = serve_excluded = tests_excluded = compare_excluded = 0
    query_ids: dict = defaultdict(list)
    zero_queries: Counter = Counter()
    any_queries: Counter = Counter()
    relates: dict = defaultdict(lambda: {"count": 0, "queries": set()})
    fanout: dict = defaultdict(lambda: {"queries": 0, "notes": 0})
    hubs_skipped: Counter = Counter()
    rel_mix: Counter = Counter()
    by_command: Counter = Counter()
    applicable = unrelated = 0
    # Up to EXAMPLES distinct queries behind each ranked link and hub, so every finding built
    # on this report can cite the queries that support it (R-VAULT-037).
    examples: dict = defaultdict(list)

    def cite(key, query):
        if query and query not in examples[key] and len(examples[key]) < EXAMPLES:
            examples[key].append(query)

    for n, event in enumerate(_events(cfg.get("logs", {}).get("dir"), days)):
        if not include_serve and _from_serve(event):
            # The app replaying logged queries (often at limit 200) is not agent retrieval;
            # counted, so the exclusion stays visible (SpecItOut#44).
            serve_excluded += 1
            continue
        if not include_tests and _from_test(event):
            tests_excluded += 1
            continue
        if not include_compare and is_compare_actor(event.get("actor")):
            compare_excluded += 1
            continue
        queries += 1
        by_command[event.get("command") or "?"] += 1
        query_string = _query_text(event)
        qid = event.get("queryId")
        results = event.get("results") or []
        for r in results:
            # R-MON-007: a direct match, or a note reached over a typed relation other than
            # relates-to, is likely applicable; one reached over relates-to or an untyped link
            # (no viaRel) is likely unrelated.
            if not r.get("depth") or (r.get("viaRel") and r.get("viaRel") != "relates-to"):
                applicable += 1
            else:
                unrelated += 1
        if not results:
            zero += 1
            zero_queries[query_string] += 1
            if qid:
                query_ids[("zero", query_string)].append(qid)
        elif event.get("matchMode") == "any":
            # No note matched every term; the OR fallback filled the answer. A gap as
            # surely as a zero, but it looks like a hit (SpecItOut#52).
            any_term += 1
            any_queries[query_string] += 1
            if qid:
                query_ids[("any", query_string)].append(qid)
        for hub in event.get("hubsSkipped") or []:
            hubs_skipped[hub] += 1
            cite(("hub", hub), query_string)
        per_src: Counter = Counter()
        for r in results:
            src, rel = r.get("viaPath"), r.get("viaRel")
            if not src or not rel:
                continue
            with_via += 1
            rel_mix[rel] += 1
            per_src[src] += 1
            if rel == "relates-to":
                # Undirected: one key per pair, so traffic in either direction adds up.
                key = tuple(sorted((src, r.get("path"))))
                relates[key]["count"] += 1
                relates[key]["queries"].add(n)
                cite(("rel", key), query_string)
        for src, k in per_src.items():
            if k >= FANOUT_MIN:
                fanout[src]["queries"] += 1
                fanout[src]["notes"] += k
                cite(("fan", src), query_string)

    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        def label(path):
            row = db.get("SELECT type, tags FROM nodes WHERE path = ?", path)
            if not row:
                return None
            tags = safe_json(row["tags"])
            return is_hub(path, row["type"], tags if isinstance(tags, list) else [])

        def fan_in(path):
            return db.get("SELECT COUNT(*) AS c FROM edges WHERE dst_path = ? AND rel = 'part-of'", path)["c"]

        # VP-19: the same file name in two folders is usually one note copied (0-Inbox and a project folder),
        # and both copies take answer slots. Template names (index, README) are left out.
        by_name: dict = defaultdict(list)
        for r in db.all("SELECT path, type FROM nodes"):
            name = r["path"].rsplit("/", 1)[-1].lower()
            if r["type"] in ("daily", "index") or name in _TEMPLATE_NAMES:
                continue
            by_name[name].append(r["path"])
        same_name = [{"name": k, "paths": sorted(v)} for k, v in sorted(by_name.items()) if len(v) > 1]

        hub_candidates = []
        for src, v in sorted(fanout.items(), key=lambda kv: (-kv[1]["queries"], -kv[1]["notes"], kv[0])):
            if label(src):
                continue   # already a hub; it only fanned out because it was a seed
            hub_candidates.append({"path": src, "queries": v["queries"], "notes_pulled_in": v["notes"],
                                   "part_of_fan_in": fan_in(src), "example_queries": examples[("fan", src)]})
            if len(hub_candidates) >= limit:
                break
    finally:
        db.close()

    absent = absent_not_captured(cfg, days, limit, include_tests, include_compare)
    top_relates = sorted(relates.items(), key=lambda kv: (-len(kv[1]["queries"]), -kv[1]["count"], kv[0]))[:limit]
    report = {
        "window_days": days,
        # VP-18: which log this reads and what it leaves out — `feedback stats` reads the query-log database
        # instead, and counts only real agent queries in its own window, so the two totals differ.
        "source": {"log": cfg.get("logs", {}).get("dir"), "format": "daily telemetry JSONL (query events)",
                   "excluded": ("app replays (vg serve), test actors and compare/bench actors unless --include-serve / "
                                "--include-tests / --include-compare"),
                   "compare": "feedback stats reads the query-log database (logDb); its `queries` counts the same "
                              "commands without serve replays, so totals differ by the replays and by window edges"},
        "queries": queries,
        "by_command": dict(by_command.most_common()),
        "zero_result_queries": zero,
        "any_term_queries": any_term,
        "absent_not_captured_queries": absent["count"],
        "approximate_applicable": {
            "likely_applicable": applicable,
            "likely_unrelated": unrelated,
            "share": round(applicable / (applicable + unrelated), 3) if applicable + unrelated else None,
            "derivation": ("approximate (R-MON-007): a returned note counts as likely applicable when it was "
                           "a direct match (depth 0) or reached over a typed relation other than relates-to, "
                           "and likely unrelated when reached over relates-to or an untyped link. Not a "
                           "measured relevance (R-VAULT-028)."),
        },
        "expansions_with_link_info": with_via,
        "hint": (None if with_via else
                 "No link info in the logs yet — it is recorded from this version on. Run queries, then re-run."),
        "expansion_rel_mix": dict(rel_mix.most_common()),
        "retype_candidates": [{"notes": list(k), "traversals": v["count"], "queries": len(v["queries"]),
                               "example_queries": examples[("rel", k)]}
                              for k, v in top_relates],
        "hub_candidates": hub_candidates,
        "hubs_skipped": [{"path": p, "queries": c, "example_queries": examples[("hub", p)]}
                         for p, c in hubs_skipped.most_common(limit)],
        "same_name_notes": {"count": len(same_name), "groups": same_name[:limit],
                            "hint": "Likely copies: merge with `vg merge <keep> <absorb>` (dry run first)."},
        "zero_result": [{"query": q, "times": c, "queryIds": query_ids[("zero", q)][-EXAMPLES:]}
                        for q, c in zero_queries.most_common(limit)],
        "any_term": [{"query": q, "times": c, "queryIds": query_ids[("any", q)][-EXAMPLES:]}
                     for q, c in any_queries.most_common(limit)],
        # Reported `--absent`, and no capture in the same session within 120 minutes (R-VAULT-025.C9).
        "absent_not_captured": absent["queries"],
    }
    if report["hint"] is None:
        del report["hint"]
    if serve_excluded:
        report["serve_excluded"] = serve_excluded
    if tests_excluded:
        report["tests_excluded"] = tests_excluded
    if compare_excluded:
        report["compare_excluded"] = compare_excluded
    return report
