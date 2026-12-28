"""Query engine, search: scope (exclusions, hubs), full-text passes, recency and coverage ranking, keyword
validation, and the vector candidate list (A-VAULT-3).

Imports query_util only; query_context and query_graph import this module.
"""

from __future__ import annotations

import math
import os
import re
import datetime as dt

from .projects import (
    empty_project_hint,
    keyword_project_warning,
    load_inventory,
    mention_pattern,
    mention_terms,
    paths_in as project_paths,
    scope_with_followed,
    unknown_project_error,
)
from .jscompat import S, UNDEF, coalesce, collation_key, js_str, now_ms, parse_iso_ms, round_to, trim, truthy
from .semantics import HUB_TAGS, HUB_TYPES, confidence_score, is_hub, status_weight
from .query_util import (
    _cfg_of, _opt, js_slice_end, normalise_keywords, safe_json, sql_int,
)


TYPE_BOOST = {
    "memory": 1.35, "decision": 1.30, "troubleshooting": 1.25, "toolchain": 1.20,
    "derived": 1.10, "concept": 1.05, "index": 0.95, "daily": 0.70, "reference": 0.90,
}


# ── scope: exclusions and hubs ───────────────────────────────────────────────


# A skipped hub is an area's table of contents. Named as a seed it lists its children
# (R-VAULT-009), which agents did not know: they ran a slug search per child instead
# (SpecItOut#48).
HUB_HINT = (" A skipped hub is a table of contents: `vg neighborhood <hub> --depth 1` lists its "
            "children with their summaries.")


class _Scope:
    """What a read query may return or walk through. Two independent rules:

    - `exclude` (config `exclude.folders` / `exclude.tags`): never returned, never traversed.
      Lifted by --include-excluded.
    - hubs (semantics.is_hub): never returned as search hits and never traversed THROUGH,
      because they connect everything under a topic. Lifted by --include-hubs, or implied
      when the caller asks for hubs by name (--type index, --tag moc).

    Skipped hubs are recorded so the result can say what was left out and the query log
    can feed the curator.
    """

    def __init__(self, opts):
        ex = {} if truthy(_opt(opts, "includeExcluded")) else (_opt(opts, "exclude") or {})
        if ex is UNDEF:
            ex = {}
        self.folders = tuple(ex.get("folders") or ())
        self.tags = set(ex.get("tags") or ())
        asked = (_opt(opts, "type") in HUB_TYPES
                 or js_str(_opt(opts, "tag")).lower() in HUB_TAGS)
        self.include_hubs = truthy(_opt(opts, "includeHubs")) or asked
        self.hubs_skipped: dict = {}
        # Daily logs mention everything worked on that day, so they match any term and
        # link to unrelated work. Reachable by asking for them (--type daily).
        daily_dir = coalesce(_opt(opts, "dailyDir"), "DailyNotes")
        self.daily_prefix = js_str(daily_dir).strip("/") + "/"
        self.include_daily = truthy(_opt(opts, "includeDaily")) or _opt(opts, "type") == "daily"
        # --keyword narrows expansion as well as seeds: a note outside the scope is not
        # context for a question inside it.
        self.keywords = normalise_keywords(_opt(opts, "keyword"))
        # --project narrows the SEEDS (search hits, the vector list) but not expansion: notes
        # outside any project (general knowledge) are still context for project work.
        # It follows the inventory's predecessor and related projects unless --project-strict (R-VAULT-022.C9).
        cfg = _opt(opts, "_cfg")
        self.project_strict = truthy(_opt(opts, "projectStrict"))
        self.projects_named, self.projects_followed = scope_with_followed(
            _opt(opts, "project"), cfg if isinstance(cfg, dict) else None, self.project_strict)
        self.projects = [*self.projects_named, *self.projects_followed]

    def describe(self) -> dict | None:
        """The answer's `scope` block: the named projects and those followed (R-VAULT-022.C9)."""
        if not self.projects_named:
            return None
        out = {"projects": self.projects_named}
        if self.projects_followed:
            out["projects_followed"] = self.projects_followed
        if self.project_strict:
            out["strict"] = True
        return out

    def excluded(self, path, tags) -> bool:
        if self.folders and path and path.startswith(self.folders):
            return True
        return bool(self.tags) and any(t in self.tags for t in tags)

    def skip(self, path, note_type, tags_json, keywords_json=None) -> bool:
        tags = safe_json(tags_json)
        if not isinstance(tags, list):
            tags = []
        if self.excluded(path, tags):
            return True
        if not self.include_daily and (note_type == "daily" or (path or "").startswith(self.daily_prefix)):
            return True
        if self.keywords and keywords_json is not None:
            kws = safe_json(keywords_json)
            if not isinstance(kws, list) or not all(k in kws for k in self.keywords):
                return True
        if not self.include_hubs and is_hub(path, note_type, tags):
            self.hubs_skipped[path] = self.hubs_skipped.get(path, 0) + 1
            return True
        return False

    def report(self, out: dict) -> dict:
        if self.hubs_skipped:
            ranked = sorted(self.hubs_skipped, key=lambda p: (-self.hubs_skipped[p], collation_key(p)))
            out["hubs_skipped"] = ranked[:10]
            if isinstance(out.get("hint"), str):
                out["hint"] += HUB_HINT
        return out


# ── search ───────────────────────────────────────────────────────────────────


def search(db, term, opts=None):
    opts = opts or {}
    if not truthy(term):
        return {"error": "search requires a term"}
    unknown = unknown_keyword_error(db, _opt(opts, "keyword")) or unknown_project_error(db, _opt(opts, "project"), _cfg_of(opts))
    if unknown:
        return unknown
    limit = coalesce(_opt(opts, "limit"), 12)
    keyword_filter = normalise_keywords(_opt(opts, "keyword"))
    scope = _Scope(opts)
    # Scope is applied INSIDE the FTS query, so the candidate window ranks only notes that
    # can be returned. Filtering after a fixed window let out-of-scope long notes fill it,
    # and a scoped query came back empty although in-scope matches existed.
    # Default (VP-2): bm25, all terms first, any term as the fallback — measured better on an
    # independent 131-query set than the one any-term pass ranked by query coverage that
    # R-VAULT-007/008 still describe (69 vs 55 top-5 hits with vectors; coverage ~4-7x slower).
    # Coverage stays available as VG_FTS_RANKING=coverage; the requirements need correcting.
    ranking = fts_ranking(opts)
    if ranking == "coverage":
        window = sql_int(max(limit * 4, COVERAGE_WINDOW))
        joiner = "OR"
        result = _search_pass(db, term, opts, limit, window, joiner, keyword_filter, scope, ranking)
    else:   # bm25: all terms first, any term as the fallback (measured better, 2026-11-15)
        window = sql_int(max(limit * 4, 40))
        joiners = ("PHRASE", "AND", "OR") if phrase_first(opts) and _NAME.search(js_str(term)) else ("AND", "OR")
        for joiner in joiners:
            result = _search_pass(db, term, opts, limit, window, joiner, keyword_filter, _Scope(opts), ranking)
            if result["results"] or joiner == "OR":
                break
    saturated = result.pop("_fts_rows") >= window
    total = result["candidates_considered"]
    if saturated:
        # The window cut the candidates short, so count every in-scope match for the log
        # (SpecItOut#44). A separate pass: widening the window itself would change ranking.
        total = _search_pass(db, term, opts, -1, -1, joiner, keyword_filter, _Scope(opts), ranking)["candidates_considered"]
    # For the query log only; the CLI and vg serve strip it before output (LOG_ONLY).
    result[LOG_ONLY] = {"matchesTotal": total, "matchesReturned": result["count"]}
    result["ranking"] = ranking
    if _opt(opts, "latestOrder") is not False:
        apply_latest(result, term)
    if not result["results"] and scope.projects:
        hint = empty_project_hint(db, scope.projects)   # VP-13
        if hint:
            result["hint"] = hint
    return with_scope_notes(db, result, opts, scope)


def with_scope_notes(db, result, opts, scope=None, projects=True):
    """The `scope` block (R-VAULT-022.C9; `projects` False leaves it out, for commands --project does not scope)
    and the warning for a keyword that is a project id (R-VAULT-006.C10)."""
    if not isinstance(result, dict) or "error" in result:
        return result
    if projects:
        described = (scope or _Scope(opts)).describe()
        if described:
            result["scope"] = described
    warning = keyword_project_warning(db, normalise_keywords(_opt(opts, "keyword")), _cfg_of(opts))
    if warning and warning not in (result.get("warning") or ""):
        result["warning"] = f"{result['warning']} {warning}" if result.get("warning") else warning
    return result


READ_HINT = "Read at most the top 1-3 paths. Use `vg neighborhood <path>` to expand context without reading files."


def search_signal(db, term, opts, result):
    """VP-21: `search` is what agents run to check "is this already recorded?", so it must say when its
    answer is probably not there. When the all-terms pass found nothing and the any-term fallback filled
    the answer, the best chunk similarity decides (the hybrid rule, VP-3): below the weak-match level
    (vectors.thresholds) it is flagged weak. The `retrieval` block also puts best_similarity and
    weak_match into the query log."""
    if not isinstance(result, dict) or "error" in result:
        return result
    from .vectors import thresholds
    WEAK_MATCH = thresholds(db, _cfg_of(opts))["weak"]
    info = {"mode": "full-text", "note": f"full text {result.get('ranking', 'bm25')}, {result.get('match_mode')}"}
    if result.get("results") and result.get("match_mode") == "any term":
        vec, why = _vector_list(db, term, opts)
        if vec is None:
            info["note"] += f"; {why}"
        else:
            top = vec[0][1][0] if vec else 0.0
            info["best_similarity"] = round_to(top)
            if top < WEAK_MATCH and not result.get("weak_match"):
                result["weak_match"] = True
                result["hint"] = (f"Weak: no note matches every term and the closest by meaning scores {top:.2f} "
                                  f"(below {WEAK_MATCH}) — the vault probably does not hold this. " + result["hint"])
    if result.get("weak_match"):
        info["weak_match"] = True
    result["retrieval"] = info
    return result


# VP-22: "where did the last <project> session leave off?" is answered by the newest daily logs and notes
# about the subject, not by the best text or meaning match (October handoffs of another project won).
_HANDOFF = re.compile(r"\b(?:hand-?offs?|re-?entry|left\s+off|leave\s+off|last\s+session|previous\s+session|"
                      r"where\s+(?:did|were)\s+(?:we|i)|pick\s+up\s+where)\b", re.I)
_HANDOFF_WORDS = frozenset("""handoff handoffs hand off hand-off re-entry reentry re entry left leave last previous
session sessions where did were we i pick up note notes status latest recent""".split())
RECENCY_DAYS = 45


def recency_question(term) -> bool:
    return bool(_HANDOFF.search(js_str(term)))


def recency_search(db, term, opts, limit=None):
    """VP-22: a handoff / re-entry question. The subject (the question without its handoff words, plus the
    --project ids) is matched against every note including daily logs, and the matches are returned newest
    first. Daily logs carry no project, so --project becomes part of the subject instead of a filter."""
    limit = coalesce(limit, coalesce(_opt(opts, "limit"), 12))
    scope = _Scope(opts)
    subject_terms = [" ".join(p) for p in query_terms(term) if not set(p) <= _HANDOFF_WORDS]
    subject = " ".join(dict.fromkeys([*scope.projects_named, *subject_terms]))
    if not subject:
        return search(db, term, opts)
    o = {**opts, "includeDaily": True, "project": None, "limit": max(40, limit * 4)}
    res = search(db, subject, o)
    if "error" in res:
        return res
    daily = js_str(coalesce(_opt(opts, "dailyDir"), "DailyNotes")).strip("/") + "/"

    # The newest daily logs that mention the subject, found directly: in a bm25 window over the whole vault a
    # log that names the project once ranks below every note about it.
    have = {r["path"] for r in res["results"]}
    if getattr(db, "kind", "sqlite") == "sqlite":
        try:
            logs = db.all("SELECT n.path FROM node_fts JOIN nodes n ON n.path = node_fts.path WHERE node_fts MATCH ? "
                          "AND substr(n.path, 1, ?) = ? ORDER BY n.path DESC LIMIT 5",
                          _fts_query(subject, "OR"), len(daily), daily)
        except Exception:
            logs = []
        extra = [r["path"] for r in logs if r["path"] not in have]
        rows_by = _rows_by_path(db, extra)
        for p in extra:
            row = rows_by.get(p)
            if row:
                res["results"].append({"path": p, "title": row["title"], "type": row["type"] or "daily",
                                       "summary": row["summary"], "updated": (row["updated_at"] or "")[:10] or UNDEF,
                                       "score": 0, "terms_matched": 1})

    def when(r):
        m = re.match(re.escape(daily) + r"(\d{4}-\d{2}-\d{2})", r["path"])
        return m.group(1) if m else js_str(r.get("updated") or "")
    # R-VAULT-010.C8 (#40): under --project, a daily log is listed only when it names the project (id, name or
    # alias); the other subject words alone matched logs of other projects' work.
    if scope.projects_named:
        cfg = _cfg_of(opts)
        pattern = mention_pattern(mention_terms(scope.projects_named, load_inventory(cfg) if cfg else []))
        if pattern:
            res["results"] = [r for r in res["results"] if not r["path"].startswith(daily)
                              or _mentions(db, cfg, r["path"], pattern)]
    cutoff = (dt.date.today() - dt.timedelta(days=RECENCY_DAYS)).isoformat()
    # Within a day the daily log comes first: it says what was done and what is next.
    rows = sorted(res["results"], key=lambda r: (when(r) >= cutoff, r.get("terms_matched") or 0, when(r),
                                                 r["path"].startswith(daily)), reverse=True)[:limit]
    out = dict(res)
    out["query"] = term
    out["results"] = rows
    out["count"] = len(rows)
    out["recency"] = {"subject": subject, "order": f"notes matching the subject, newest first (last {RECENCY_DAYS} "
                      "days before older ones), daily logs included"}
    out["hint"] = ("A handoff question: the newest notes and daily logs about the subject come first. Read the top "
                   "daily log entry and any re-entry note before anything older.")
    out[LOG_ONLY] = {**res.get(LOG_ONLY, {}), "matchesReturned": len(rows)}
    return with_scope_notes(db, out, opts, scope)


def _mentions(db, cfg, path, pattern) -> bool:
    """Whether a note's text matches `pattern`: the file when the vault is known, else the indexed text."""
    text = None
    if cfg and cfg.get("vault"):
        try:
            with open(os.path.join(cfg["vault"], path), encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            text = None
    if text is None:
        try:
            row = db.get("SELECT title, body FROM node_fts WHERE path = ?", path)
            text = f"{row['title']}\n{row['body']}" if row else ""
        except Exception:
            row = db.get("SELECT title, summary FROM nodes WHERE path = ?", path)
            text = f"{row['title']}\n{row['summary']}" if row else ""
    return bool(pattern.search(text))


# R-VAULT-010.C7 (#37, VP-28): "what did the latest measurement show?" returned older evaluation notes first, the
# newest scoring within a few percent of them. A latest-result question breaks such near-ties by date instead.
_LATEST = re.compile(r"\b(?:latest|newest|most\s+recent|current)\b", re.I)
NEAR_TIE = 0.10
LATEST_ORDER = (f"latest-result question: near-ties (scores within {round(NEAR_TIE * 100)}%) between notes of the "
                "same type broken by `updated`, newest first")


def latest_question(term) -> bool:
    return bool(_LATEST.search(js_str(term)))


def latest_first(items: list, score, kind, updated, group=None) -> list:
    """Reorder near-ties by date. Walking down the ranked list, a run of items scoring within NEAR_TIE of the
    run's first (and in the same `group`, when given) is a near-tie; within it the places held by notes of one
    type are refilled with those notes newest first (stable otherwise)."""
    items = list(items)
    i = 0
    while i < len(items):
        lead = score(items[i]) or 0
        j = i + 1
        while j < len(items) and (score(items[j]) or 0) >= lead * (1 - NEAR_TIE) - 1e-9 \
                and (group is None or group(items[j]) == group(items[i])):
            j += 1
        if j - i > 1:
            run = items[i:j]
            by_type: dict = {}
            for k, it in enumerate(run):
                by_type.setdefault(kind(it) or "", []).append(k)
            for places in by_type.values():
                if len(places) > 1:
                    ordered = sorted((run[k] for k in places), key=lambda it: js_str(updated(it) or ""), reverse=True)
                    for k, it in zip(places, ordered):
                        items[i + k] = it
        i = j
    return items


def apply_latest(out: dict, term) -> dict:
    """search(): a latest-result question reorders its results' near-ties by date and says so in `recency`."""
    if not latest_question(term) or not out.get("results"):
        return out
    before = [r["path"] for r in out["results"]]
    rows = latest_first(out["results"], lambda r: r.get("score"), lambda r: r.get("type"), lambda r: r.get("updated"))
    out["results"] = rows
    out["recency"] = {"order": LATEST_ORDER, "moved": sum(1 for a, r in zip(before, rows) if a != r["path"])}
    return out


# Two or more capitalised words in a row: a name ("Space Invaders"), tried as a phrase first (VP-9).
_NAME = re.compile(r"\b[A-Z][\w-]*(?:\s+[A-Z][\w-]*)+")


def phrase_first(opts) -> bool:
    """VP-9: run a capitalised multi-word name as a phrase before the all-terms pass. VG_PHRASE_FIRST=1
    or the configuration's `phraseFirst`; opt-in until measured on real feedback (VP-4)."""
    cfg = _opt(opts, "_cfg")
    v = os.environ.get("VG_PHRASE_FIRST") or (cfg.get("phraseFirst") if isinstance(cfg, dict) else None) or ""
    return str(v).lower() in ("1", "true", "on", "yes")


def fts_ranking(opts) -> str:
    """Full-text ranking: "bm25" (default — all terms, then any term, bm25 order) or "coverage" (R-VAULT-008).
    VG_FTS_RANKING or the configuration's `ranking` chooses; measured with runtime/eval before changing."""
    cfg = _opt(opts, "_cfg")
    v = os.environ.get("VG_FTS_RANKING") or (cfg.get("ranking") if isinstance(cfg, dict) else None) or "bm25"
    return "coverage" if str(v).lower() == "coverage" else "bm25"


# Key of a result's log-only fields: recorded in the query event, never printed.
LOG_ONLY = "_log"


def _search_pass(db, term, opts, limit, window, joiner, keyword_filter, scope, ranking="coverage"):
    _LAST_TERM["t"] = term
    _LAST_TERM["joiner"] = joiner
    fts_rows = _scoped_fts(db, _fts_query(term, joiner), window, keyword_filter, scope)
    terms = query_terms(term)
    lowered = term.lower()
    tag_rows = db.all("""
    SELECT n.path, n.title, n.type, n.area, n.project, n.projects, n.status, n.confidence,
           n.tags, n.keywords, n.summary, n.word_count, n.updated_at,
           GROUP_CONCAT(t.tag) AS matched_tags
    FROM tags t
    JOIN nodes n ON n.path = t.path
    WHERE t.tag = ? OR t.tag LIKE ?
    GROUP BY n.path
    LIMIT ?
  """, lowered, f"%{lowered}%", sql_int(limit * 2))

    merged: dict = {}
    # R-VAULT-008: the text-match component is query coverage — the mean over the query's terms of
    # 1.0 (title, tags or headings), 0.4 (body only) or 0, length-normalised; bm25 breaks ties.
    best = max((abs(r["fts_rank"]) for r in fts_rows), default=0) or 1
    all_n = len(terms) if joiner in ("AND", "PHRASE") else 0
    for row in fts_rows:
        if ranking == "coverage":
            cov, n_found = coverage(terms, row.get("f_title"), row.get("f_tags"), row.get("f_headings"),
                                    row.get("f_body"), row["word_count"])
        else:   # bm25 relative to the best match in this pass
            cov, n_found = abs(row["fts_rank"]) / best, all_n
            if all_n:
                cov *= _field_factor(terms, row.get("f_title"), row.get("f_headings"))
        merged[row["path"]] = {**row, "base": cov, "found": n_found, "matched_tags": []}
    for row in tag_rows:
        existing = merged.get(row["path"])
        matched = row["matched_tags"].split(",") if row["matched_tags"] else []
        if existing is not None:
            existing["matched_tags"] = matched
            if ranking != "coverage":
                existing["base"] = min(1, existing["base"] * 1.6)
        elif ranking != "coverage":
            merged[row["path"]] = {**row, "base": 0.45, "found": 0, "matched_tags": matched, "fts_rank": 0}
        else:
            cov, n_found = coverage(terms, row["title"], " ".join(safe_json(row["tags"]) or []), "", "",
                                    row["word_count"])
            merged[row["path"]] = {**row, "base": cov, "found": n_found, "matched_tags": matched, "fts_rank": 0}

    # A term that IS a note's file name (slug) or vault path names that note (SpecItOut#46).
    # The path is not in the FTS index, so the named note could rank below notes that only
    # repeat its words. It is ranked first; its score is left as computed, and every filter
    # and the scope still apply to it.
    exact = set()
    for row in _exact_name_rows(db, term):
        exact.add(row["path"])
        if row["path"] not in merged:
            merged[row["path"]] = {**row, "base": 1.0, "matched_tags": []}

    now = now_ms()
    results = []
    o_type, o_area = _opt(opts, "type"), _opt(opts, "area")
    o_status, o_tag = _opt(opts, "status"), _opt(opts, "tag")
    in_projects = project_paths(db, scope.projects) if scope.projects else None
    for row in merged.values():
        if truthy(o_type) and row["type"] != o_type:
            continue
        if in_projects is not None and row["path"] not in in_projects:
            continue
        if truthy(o_area) and row["area"] != o_area:
            continue
        if truthy(o_status) and row["status"] != o_status:
            continue
        if not truthy(_opt(opts, "includeStale")) and not truthy(o_status) and row["status"] in ("superseded", "wrong"):
            continue
        if truthy(o_tag) and o_tag.lower() not in safe_json(row["tags"]):
            continue
        # Keywords NARROW the scope (they do not boost rank).
        if keyword_filter and not all(kw in safe_json(row["keywords"]) for kw in keyword_filter):
            continue
        if scope.skip(row["path"], row["type"], row["tags"]):
            continue

        score = (row["base"] * confidence_score(row["confidence"]) * status_weight(row["status"])
                 * TYPE_BOOST.get(row["type"], 1.0) * _recency_boost(row["updated_at"], now))
        results.append({
            "path": row["path"],
            "title": row["title"],
            "type": row["type"] or None,
            "project": row["project"] or None,
            "projects": safe_json(row.get("projects")) or UNDEF,
            "status": row["status"],
            "confidence": row["confidence"],
            "tags": safe_json(row["tags"]),
            "keywords": safe_json(row["keywords"]),
            "matched_tags": row["matched_tags"],
            "summary": row["summary"],
            "words": row["word_count"],
            "updated": row["updated_at"][:10] if row["updated_at"] is not None else UNDEF,
            "score": round_to(score),
            "_bm25": row.get("fts_rank") or 0,
            "_found": row.get("found", 0),
        })

    results.sort(key=lambda r: (r["path"] not in exact, -r["score"], r["_bm25"], collation_key(r["path"])))
    all_found = bool(results) and bool(terms) and results[0]["_found"] >= len(terms)
    top = results[:js_slice_end(limit, len(results))]
    # VP-9: how many of the query's terms each returned note covers. The all-terms pass covers every
    # term by construction; otherwise count them for the returned notes only (cheap: a dozen rows).
    for r in top:
        if joiner in ("AND", "PHRASE") and ranking != "coverage":
            r["terms_matched"] = len(terms)
        elif ranking == "coverage":
            r["terms_matched"] = r["_found"]
        else:
            r["terms_matched"] = None
    pending = [r["path"] for r in top if r.get("terms_matched") is None]
    if pending:
        counts = _terms_per_path(db, terms, pending, whole_terms(term))
        for r in top:
            if r.get("terms_matched") is None:
                r["terms_matched"] = counts.get(r["path"], 0)
    for r in results:
        r.pop("_bm25", None)
        r.pop("_found", None)
    best_cover = max((r.get("terms_matched", 0) for r in top), default=0)
    # Weak when no returned note covers more than one term of a several-term query: the any-term
    # fallback's answer then shares only the most generic word with the question (VP-9).
    weak = bool(top) and len(terms) > 1 and best_cover <= 1
    out = {
        "_fts_rows": len(fts_rows),
        "query": term,
        # "all terms" when the top match covers every query term; "any term" when even the best
        # candidate shares only some of them (SpecItOut#52: it may share one word with the question).
        "match_mode": "all terms" if all_found else "any term",
        "count": len(top),
        # Not a total match count and not comparable across --limit values: the
        # candidate window grows with limit. Use `count` with a high --limit instead.
        "candidates_considered": len(results),
        "results": top,
        "hint": (_no_match_hint(keyword_filter) if not top else
                 READ_HINT),
        "terms": len(terms),
    }
    if weak:
        out["weak_match"] = True
        out["hint"] = (f"Weak: no result covers more than one of the {len(terms)} query terms — the vault probably "
                       "does not hold this. " + out["hint"])
    return scope.report(out)


COVERAGE_WINDOW = 200
_LAST_TERM: dict = {}   # the raw term, for stores that build their own full-text query
STOPWORDS = frozenset("""a about an and are as at be by can do does for from has have how i in into is it its
of on or that the their there this to was what when where which who why will with without you your vs not
no did should would could""".split())
_WORD = re.compile(r"[a-z0-9]+")


def query_terms(term) -> list[str]:
    """The query's terms for coverage: lower-cased, punctuation stripped, stopwords removed (all
    kept when every term is a stopword). Each term is a tuple of its alphanumeric parts."""
    raw = [t for t in re.split(S + "+", trim(js_str(term)).lower()) if t]
    parts = [tuple(_WORD.findall(t)) for t in raw]
    parts = [p for p in parts if p]
    kept = [p for p in parts if not (len(p) == 1 and p[0] in STOPWORDS)]
    return list(dict.fromkeys(kept or parts))


def _found_in(term_parts, words) -> bool:
    return all(any(w.startswith(p) for w in words) for p in term_parts)


def coverage(terms, title, tags, headings, body, word_count):
    """(score, terms found anywhere) per R-VAULT-008."""
    if not terms:
        return 0.0, 0
    strong = set(_WORD.findall(" ".join(x or "" for x in (title, tags, headings)).lower()))
    weak = None
    total, found = 0.0, 0
    for t in terms:
        if _found_in(t, strong):
            total += 1.0
            found += 1
            continue
        if weak is None:
            weak = set(_WORD.findall((body or "").lower()))
        if _found_in(t, weak):
            total += 0.4
            found += 1
    words = word_count or 0
    return (total / len(terms)) / (1 + math.log(1 + words / 300)), found


# R-VAULT-007.C13: the share of an all-terms match's score kept when no term is in the title or a
# heading. Measured on the 59 useful queries of the labelled baseline (#36): 0.4 and 0.25 gave 22 top-1
# useful and recall@3 0.613; 0.55 to 0.7 gave 22 and 0.630; 1.0 (no factor) 21 and 0.621. 0.4 is the largest
# measured value at which `search "GUI history research"` ranks a note titled with it first (VP-45):
# above it, a `verified` note holding one term in its title outranks the `observed` titled notes.
BODY_ONLY_FACTOR = 0.4


def _field_factor(terms, title, headings) -> float:
    """R-VAULT-007.C13, all-terms pass: 1.0 when the title or the headings hold every term, falling to
    BODY_ONLY_FACTOR when they hold none. FTS5's bm25 sums the weighted frequencies of all columns into
    one saturated frequency over the whole row's length, so the column weights (C3) alone let a short
    body match outrank a long note titled with every term once the confidence and type factors applied."""
    if not terms:
        return 1.0
    strong = set(_WORD.findall(" ".join(x or "" for x in (title, headings)).lower()))
    share = sum(1 for t in terms if _found_in(t, strong)) / len(terms)
    return BODY_ONLY_FACTOR + (1 - BODY_ONLY_FACTOR) * share


def _terms_per_path(db, terms, paths, whole=frozenset()) -> dict:
    """How many query terms each note contains, by the full-text index itself: one indexed lookup per
    term over the given notes (VP-9). Word-splitting whole bodies in Python cost ~0.7 s per query."""
    counts = {p: 0 for p in paths}
    marks = ",".join("?" * len(paths))
    pg = getattr(db, "kind", "sqlite") == "postgres"
    for parts in terms:
        try:
            if pg:
                from .pgstore import FTS_CONFIG
                q = " & ".join(p if parts in whole else f"{p}:*" for p in parts)
                rows = db.all(f"SELECT path FROM node_fts WHERE tsv @@ to_tsquery(?::regconfig, ?) AND path IN ({marks})",
                              os.environ.get("VG_PG_FTS_CONFIG") or FTS_CONFIG, q, *paths)
            else:
                q = (f'"{" ".join(parts)}"' if parts in whole else " AND ".join(f'"{p}"*' for p in parts))
                rows = db.all(f"SELECT path FROM node_fts WHERE node_fts MATCH ? AND path IN ({marks})", q, *paths)
        except Exception:  # an unparsable term counts as absent
            continue
        for r in rows:
            counts[r["path"]] = counts.get(r["path"], 0) + 1
    return counts


def _no_match_hint(keywords):
    if keywords:
        # A scoped miss is as likely a wrong scope as a vault gap (R-VAULT-006).
        return (f"No match within keyword scope {', '.join(keywords)}. Check the scope with `vg keywords` "
                "(the vocabulary and how many notes carry each), or drop --keyword; only if the unscoped "
                "query also misses, derive and capture the answer with /vault-capture.")
    return ("No vault match. Widen the term, try `vg tags` to see the vocabulary, then derive and "
            "capture the answer with /vault-capture.")


def unknown_keyword_error(db, *values):
    """R-VAULT-006: a scope keyword that no indexed note carries is an error naming the
    nearest keywords, not an empty result. "Unknown" is decided against the index, not
    KEYWORDS.md. Returns the error dict, or None when every keyword is carried."""
    wanted = [k for v in values for k in normalise_keywords(v)]
    if not wanted:
        return None
    counts = {r["keyword"]: r["c"] for r in db.all("SELECT keyword, COUNT(*) AS c FROM keywords GROUP BY keyword")}
    for kw in wanted:
        if kw not in counts:
            err = {"error": f"unknown keyword '{kw}'", "nearest": nearest_keywords(kw, counts)}
            try:
                is_project = db.get("SELECT 1 AS x FROM projects WHERE project = ? LIMIT 1", kw)
            except Exception:  # an index from before the projects table
                is_project = None
            if is_project:
                # VP-6: a project is metadata, not a keyword scope.
                err["hint"] = f"'{kw}' is a project id: scope with --project {kw} instead of --keyword."
            return err
    return None


def nearest_keywords(kw, counts, n=5):
    """Up to `n` carried keywords closest to `kw`: containment either way first (a truncated
    `vaul`, or `swift` for `swiftui`), then string similarity, then how many notes carry it.
    Never empty while the index carries any keyword, so the caller always has a next step."""
    import difflib

    def key(cand):
        contains = kw in cand or cand in kw
        return (-int(contains), -difflib.SequenceMatcher(None, kw, cand).ratio(), -counts[cand], cand)
    return sorted(counts, key=key)[:n]


def _exact_name_rows(db, term):
    """Notes whose file name (without `.md`) or vault path equals a one-word term, ignoring
    case. A term with spaces is a question, not a name, and matches nothing here."""
    name = trim(js_str(term))
    if not name or re.search(S, name):
        return []
    name = name.lower()
    if name.endswith(".md"):
        name = name[:-3]
    return db.all("""
    SELECT n.path, n.title, n.type, n.area, n.project, n.projects, n.status, n.confidence,
           n.tags, n.keywords, n.summary, n.word_count, n.updated_at
    FROM nodes n
    WHERE LOWER(n.path) = ? OR LOWER(n.path) LIKE ? ESCAPE '\\'
    ORDER BY n.path
  """, f"{name}.md", "%/" + re.sub(r"([%_\\])", r"\\\1", name) + ".md")


_FTS_SQL = """
    SELECT n.path, n.title, n.type, n.area, n.project, n.projects, n.status, n.confidence,
           n.tags, n.keywords, n.summary, n.word_count, n.updated_at,
           node_fts.title AS f_title, node_fts.tags AS f_tags, node_fts.headings AS f_headings,
           node_fts.body AS f_body,
           bm25(node_fts, 0.0, 8.0, 6.0, 4.0, 1.0) AS fts_rank
    FROM node_fts
    JOIN nodes n ON n.path = node_fts.path
    WHERE node_fts MATCH ?
    ORDER BY fts_rank
    LIMIT ?
  """


def _scoped_fts(db, query, limit, keywords, scope):
    if getattr(db, "kind", "sqlite") == "postgres":
        from .pgstore import fts_rows
        return fts_rows(db, _LAST_TERM.get("t", ""), limit, keywords, scope.folders, scope.include_daily,
                        scope.daily_prefix, _LAST_TERM.get("joiner", "OR"), scope.projects)
    sql, args = _FTS_SQL.replace("WHERE node_fts MATCH ?", "WHERE node_fts MATCH ?{extra}"), [query]
    extra = []
    for kw in keywords:
        extra.append("AND n.path IN (SELECT path FROM keywords WHERE keyword = ?)")
        args.append(kw)
    if scope.projects:
        extra.append("AND n.path IN (SELECT path FROM projects WHERE project IN ("
                     + ", ".join("?" for _ in scope.projects) + "))")
        args += scope.projects
    for folder in scope.folders:
        extra.append("AND substr(n.path, 1, ?) <> ?")
        args += [len(folder), folder]
    if not scope.include_daily:
        extra.append("AND n.type <> 'daily' AND substr(n.path, 1, ?) <> ?")
        args += [len(scope.daily_prefix), scope.daily_prefix]
    sql = sql.format(extra=("\n      " + "\n      ".join(extra)) if extra else "")
    try:
        return db.all(sql, *args, limit)
    except Exception:  # malformed FTS expression
        return []


def whole_token(token) -> bool:
    """R-VAULT-007.C15: a term matched as whole tokens, not as a prefix — five or fewer characters
    written with a capital (a name: "Psion" is not "psionic") or any term with a digit ("4.2" is not
    "4 25", "OS/2" is not "OS/20")."""
    t = js_str(token)
    if any(c.isdigit() for c in t):
        return True
    return len(t) <= 5 and any(c.isupper() for c in t)


def whole_terms(term) -> set:
    """The query's terms (as `query_terms` gives them) that are matched as whole tokens (C15)."""
    out = set()
    for t in re.split(S + "+", trim(js_str(term))):
        parts = tuple(_WORD.findall(t.lower()))
        if parts and whole_token(t):
            out.add(parts)
    return out


def _fts_query(term, joiner):
    tokens = [t for t in re.split(S + "+", trim(term)) if t]
    tokens = [t for t in (re.sub(r'["*()]', "", t) for t in tokens) if t]
    if not tokens:
        return '""'

    def quoted(t):
        return f'"{t}"' if whole_token(t) else f'"{t}"*'

    if len(tokens) == 1:
        return quoted(tokens[0])
    if joiner == "PHRASE":
        return '"' + " ".join(tokens) + '"'
    return f" {joiner} ".join(quoted(t) for t in tokens)


def _db_file(db) -> str:
    for r in db.all("PRAGMA database_list"):
        if r.get("name") == "main":
            return r.get("file") or ""
    return ""


def _eligible_paths(db, opts) -> set:
    """Every note the scope and filters allow (R-VAULT-007), so the vector list is scoped before fusion."""
    scope = _Scope(opts)
    kw = normalise_keywords(_opt(opts, "keyword"))
    o = {k: _opt(opts, k) for k in ("type", "area", "status", "tag")}
    in_projects = project_paths(db, scope.projects) if scope.projects else None
    out = set()
    for r in db.all("SELECT path, type, area, status, tags, keywords FROM nodes"):
        if truthy(o["type"]) and r["type"] != o["type"]:
            continue
        if in_projects is not None and r["path"] not in in_projects:
            continue
        if truthy(o["area"]) and r["area"] != o["area"]:
            continue
        if truthy(o["status"]) and r["status"] != o["status"]:
            continue
        if not truthy(_opt(opts, "includeStale")) and not truthy(o["status"]) and r["status"] in ("superseded", "wrong"):
            continue
        if truthy(o["tag"]) and o["tag"].lower() not in (safe_json(r["tags"]) or []):
            continue
        if kw and not all(k in (safe_json(r["keywords"]) or []) for k in kw):
            continue
        if scope.skip(r["path"], r["type"], r["tags"]):
            continue
        out.add(r["path"])
    return out


def _vector_list(db, term, opts):
    """(notes ranked by best-chunk cosine, retrieval-mode note). Never raises: without an embedder or
    vectors the caller falls back to full-text seeds and says so (R-VAULT-027, R-VAULT-045)."""
    from .vectors import Embedder, EmbedderUnavailable
    cfg = _opt(opts, "_cfg")
    if not isinstance(cfg, dict):
        return None, "full-text only: no configuration passed for the embedder"
    try:
        have = db.get("SELECT COUNT(*) AS c FROM chunks WHERE vec IS NOT NULL")["c"]
    except Exception:
        have = 0
    emb = _opt(opts, "_embedder")
    if not emb or emb is UNDEF:
        emb = Embedder(cfg)
    if not emb.available:
        return None, f"full-text only: vector retrieval unavailable — {emb.reason}"
    if not have:
        return None, "full-text only: the index has no vectors yet — run `sio-vault vectors sync`"
    try:
        if getattr(db, "kind", "sqlite") == "postgres":
            from .pgstore import vector_hits
            exact = (cfg.get("store") or {}).get("vectorIndex") == "exact"
            from .vectors import query_prefix
            resp = {"hits": vector_hits(db, emb.embed([query_prefix(cfg, emb.model) + term])[0], k=300, paths=_eligible_paths(db, opts),
                                        exact=exact)}
        else:
            from .vectors import query_prefix
            resp = emb.search(_db_file(db), query=query_prefix(cfg, emb.model) + term, k=300, paths=_eligible_paths(db, opts))
    except EmbedderUnavailable as err:
        return None, f"full-text only: {err}"
    from .vectors import KEY_HEADING
    best: dict = {}
    for h in resp["hits"]:
        if h["path"] not in best:
            best[h["path"]] = (h["score"], "" if h["heading"] == KEY_HEADING else h["heading"])
    ranked = sorted(best.items(), key=lambda kv: -kv[1][0])
    return ranked, f"hybrid: full-text {fts_ranking(opts)} + chunk vectors, reciprocal rank fusion (k=60)"


def _rows_by_path(db, paths):
    if not paths:
        return {}
    marks = ",".join("?" * len(paths))
    return {r["path"]: r for r in db.all(f"""
    SELECT n.path, n.title, n.type, n.area, n.project, n.projects, n.status, n.confidence,
           n.tags, n.keywords, n.summary, n.word_count, n.updated_at
    FROM nodes n WHERE n.path IN ({marks})""", *paths)}


def _recency_boost(iso, now):
    """Gentle recency preference — 1.0 today decaying toward 0.85 after ~2 years."""
    if not truthy(iso):
        return 0.9
    parsed = parse_iso_ms(iso)
    if parsed is None:
        return 1
    age_days = (now - parsed) / 86_400_000
    if age_days < 0:
        return 1
    return 0.85 + 0.15 * math.exp(-age_days / 365)
