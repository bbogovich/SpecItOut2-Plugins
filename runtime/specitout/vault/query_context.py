"""Query engine, context: node detail, neighborhood, hybrid seeds (full-text, vectors, entity links), rerank,
and `context` itself with its fusion and weak modes (A-VAULT-3).

Imports query_util, query_search and query_read.
"""

from __future__ import annotations

import os
import re

from .jscompat import S, UNDEF, coalesce, collation_key, js_str, round_to, trim, truthy
from .semantics import RELATES_TO_MAX_WEIGHT, inverse_rel, resolve_rel_filter
from .query_util import (
    HOP_DECAY, _cfg_of, _opt, _split_paths, js_slice_end, normalise_keywords, safe_json,
)
from .query_search import (
    HUB_HINT, LOG_ONLY, READ_HINT, _Scope, _terms_per_path, whole_terms, _WORD, _eligible_paths, _found_in, _rows_by_path, _vector_list, LATEST_ORDER, latest_first, latest_question, query_terms, recency_question, recency_search, search, search_signal,
    unknown_keyword_error, with_scope_notes,
)
from .query_read import (
    _title_of, resolve_path,
)


CONTEXT_DEPTH = 1
CONTEXT_LIMIT = 10


# ── node / links ─────────────────────────────────────────────────────────────


def node_detail(db, path_input):
    path = resolve_path(db, path_input)
    node = db.get("SELECT * FROM nodes WHERE path = ?", path)
    if not node:
        return {"error": f"Note not found: {js_str(path_input)}", "resolved": path}
    out = db.all("""
    SELECT e.dst_path AS path, e.rel, e.weight, e.annotated, e.note, n.title
    FROM edges e LEFT JOIN nodes n ON n.path = e.dst_path
    WHERE e.src_path = ? ORDER BY e.weight DESC, e.dst_path
  """, path)
    incoming = db.all("""
    SELECT e.src_path AS path, e.rel, e.weight, e.annotated, e.note, n.title
    FROM edges e JOIN nodes n ON n.path = e.src_path
    WHERE e.dst_path = ? ORDER BY e.weight DESC, e.src_path
  """, path)

    def incoming_edge(e):
        d = _fmt_edge(e)
        d["rel"] = inverse_rel(e["rel"])
        d["stated_rel"] = e["rel"]
        return d

    return {
        "path": node["path"],
        "title": node["title"],
        "type": node["type"] or None,
        "area": node["area"],
        "project": node["project"] or None,
        "projects": safe_json(node.get("projects")) or UNDEF,
        "status": node["status"],
        "confidence": node["confidence"],
        "source": node["source"] or None,
        "tags": safe_json(node["tags"]),
        "summary": node["summary"],
        "words": node["word_count"],
        "created": node["created"] or None,
        "updated": node["updated_at"][:10] if node["updated_at"] is not None else UNDEF,
        "outgoing": [_fmt_edge(e) for e in out],
        "incoming": [incoming_edge(e) for e in incoming],
    }


def _fmt_edge(e):
    d = {
        "path": e["path"],
        "title": e["title"],
        "rel": e["rel"],
        "weight": round_to(e["weight"]),
        "typed": bool(e["annotated"]),
    }
    if truthy(e["note"]):
        d["note"] = e["note"]
    return d


# ── neighborhood ─────────────────────────────────────────────────────────────


def neighborhood(db, seeds, opts=None):
    opts = opts or {}
    depth = coalesce(_opt(opts, "depth"), 2)
    limit = coalesce(_opt(opts, "limit"), 40)
    min_relevance = coalesce(_opt(opts, "minRelevance"), 0.12)
    rel_filter = resolve_rel_filter(_opt(opts, "rel"))
    direction = coalesce(_opt(opts, "direction"), "both")
    include_stale = truthy(_opt(opts, "includeStale"))
    typed_only = truthy(_opt(opts, "typedOnly"))
    scope = _Scope(opts)
    keyword_expand = _opt(opts, "keywordExpand") is not False
    # Structural links weigh ~1.0, so without a per-hop factor a note two hops away ties
    # with a direct neighbour and the limit is filled in path order, not by distance.
    hop_decay = coalesce(_opt(opts, "hopDecay"), HOP_DECAY)
    unknown = unknown_keyword_error(db, _opt(opts, "keyword"))
    if unknown:
        return unknown

    seed_paths = [p for p in (resolve_path(db, s) for s in seeds) if p]
    missing = [p for p in seed_paths if not db.get("SELECT 1 FROM nodes WHERE path = ?", p)]
    valid = [p for p in seed_paths if p not in missing]
    if not valid:
        return {"error": "No seed note resolved", "requested": seeds, "missing": missing}

    get_out = """
    SELECT e.dst_path AS path, e.rel, e.weight, e.annotated, n.title, n.type, n.status, n.confidence, n.summary,
           n.tags, n.keywords
    FROM edges e LEFT JOIN nodes n ON n.path = e.dst_path
    WHERE e.src_path = ?
  """
    get_in = """
    SELECT e.src_path AS path, e.rel, e.weight, e.annotated, n.title, n.type, n.status, n.confidence, n.summary,
           n.tags, n.keywords
    FROM edges e JOIN nodes n ON n.path = e.src_path
    WHERE e.dst_path = ?
  """

    best: dict = {}
    edges: dict = {}
    queue: list = []
    for seed in valid:
        best[seed] = {"relevance": 1, "depth": 0, "via": None}
        queue.append({"path": seed, "relevance": 1, "depth": 0})

    while queue:
        queue.sort(key=lambda q: -q["relevance"])   # stable sort: equal relevance keeps queue order
        current = queue.pop(0)
        if current["depth"] >= depth:   # a NaN depth compares false and never stops
            continue
        if len(best) > limit * 4:
            break

        candidates = []
        if direction != "in":
            for e in db.all(get_out, current["path"]):
                candidates.append({**e, "dir": "out", "effRel": e["rel"]})
        if direction != "out":
            for e in db.all(get_in, current["path"]):
                candidates.append({**e, "dir": "in", "effRel": inverse_rel(e["rel"])})

        for cand in candidates:
            if rel_filter is not None and cand["effRel"] not in rel_filter and cand["rel"] not in rel_filter:
                continue
            if not include_stale and cand["status"] in ("superseded", "wrong"):
                continue
            if typed_only and not cand["annotated"]:
                continue
            # Seeds were named by the caller and are always kept; everything reached from
            # them is subject to the scope (a hub seed still lists its own children).
            if cand["path"] not in valid and scope.skip(cand["path"], cand["type"], cand["tags"],
                                                        cand["keywords"] if keyword_expand else None):
                continue
            weight = cand["weight"]
            if cand["rel"] == "relates-to":
                weight = min(weight, RELATES_TO_MAX_WEIGHT)
            relevance = current["relevance"] * weight * hop_decay
            if relevance < min_relevance:
                continue

            if cand["dir"] == "out":
                edge_key = f"{current['path']}|{cand['rel']}|{cand['path']}"
            else:
                edge_key = f"{cand['path']}|{cand['rel']}|{current['path']}"
            if edge_key not in edges:
                edges[edge_key] = {
                    "src": current["path"] if cand["dir"] == "out" else cand["path"],
                    "dst": cand["path"] if cand["dir"] == "out" else current["path"],
                    "rel": cand["rel"],
                    "weight": round_to(cand["weight"]),
                    "typed": bool(cand["annotated"]),
                }

            prior = best.get(cand["path"])
            if prior is None or relevance > prior["relevance"]:
                best[cand["path"]] = {
                    "relevance": relevance,
                    "depth": current["depth"] + 1,
                    "via": f"{current['path']} --{cand['effRel']}-->",
                    "title": cand["title"],
                    "type": cand["type"],
                    "status": cand["status"],
                    "confidence": cand["confidence"],
                    "summary": cand["summary"],
                }
                queue.append({"path": cand["path"], "relevance": relevance, "depth": current["depth"] + 1})

    nodes = []
    for path, meta in best.items():
        title = meta.get("title")
        nodes.append({
            "path": path,
            "title": title if title is not None else _title_of(db, path),
            "type": meta.get("type"),
            "status": meta.get("status"),
            "confidence": meta.get("confidence"),
            "depth": meta["depth"],
            "relevance": round_to(meta["relevance"]),
            "summary": UNDEF if meta["depth"] == 0 else (meta.get("summary") if truthy(meta.get("summary")) else UNDEF),
            "via": UNDEF if meta.get("via") is None else meta["via"],
        })
    # --skip: notes the caller already has (usually the previous round's results). They are
    # still walked THROUGH — that is the point of expanding from them — but never returned
    # again, and the limit counts only new notes.
    skip = set(_split_paths(_opt(opts, "skip")))
    if skip:
        nodes = [n for n in nodes if n["path"] not in skip]
    nodes.sort(key=lambda n: (-n["relevance"], collation_key(n["path"])))
    nodes = nodes[:js_slice_end(limit, len(nodes))]

    keep = {n["path"] for n in nodes}
    return with_scope_notes(db, scope.report({
        "seeds": valid,
        "depth": depth,
        "rel_filter": coalesce(_opt(opts, "rel"), None),
        "node_count": len(nodes),
        "nodes": nodes,
        "edges": [e for e in edges.values() if e["src"] in keep and e["dst"] in keep],
    }), opts, projects=False)


FUSE_DEPTH = 50   # full-text candidates taken into the fusion


_ENTITY_STOP = frozenset("""a an and are as at be by can do does for from has have how i in is it its of on or
the to was what when where which who why with without not no vs via into over under about after before
note notes index reference guide overview misc general new old""".split())
ENTITY_MAX_TOKENS = 4


def _tokens(text) -> list[str]:
    return [t for t in re.split(r"[^0-9a-z]+", js_str(text).lower()) if t]


def entity_mode(opts) -> bool:
    """Entity-link seeds (HippoRAG 2-style query-to-node linking): notes the query names by title join
    the fusion as a third list. --entity-links, VG_ENTITY=1 or the configuration's `entityLinking`; measured before adoption."""
    if truthy(_opt(opts, "entityLinks")):
        return True
    cfg = _opt(opts, "_cfg")
    v = os.environ.get("VG_ENTITY") or (cfg.get("entityLinking") if isinstance(cfg, dict) else None) or ""
    return str(v).lower() in ("1", "true", "on", "yes")


def _entity_list(db, term, eligible) -> list[str]:
    """Notes whose short title (at most ENTITY_MAX_TOKENS words, at least two of them not stopwords)
    has every word in the query: "swift import UniformTypeIdentifiers" names `swift-uniformtypeidentifiers`.
    More specific titles (more words) first, then shorter paths."""
    q = set(_tokens(term))
    if not q:
        return []
    hits = []
    for r in db.all("SELECT path, title FROM nodes"):
        if eligible is not None and r["path"] not in eligible:
            continue
        name = r["title"] or r["path"].rsplit("/", 1)[-1][:-3]
        toks = _tokens(name)
        if not toks or len(toks) > ENTITY_MAX_TOKENS:
            continue
        content = [t for t in toks if t not in _ENTITY_STOP]
        # Two or more content words: a single word ("swiftui", "angular") names a broad overview note,
        # which would crowd the specific answer out of the three seeds (measured on the query log).
        if len(content) < 2 or sum(len(t) for t in content) < 6:
            continue
        if all(t in q for t in toks if t not in _ENTITY_STOP):
            hits.append((-len(content), len(r["path"]), r["path"]))
    return [p for _, _, p in sorted(hits)]


def _hybrid_seeds(db, term, opts, n_seeds):
    """Seeds for one query, or — with `also` (retrieval proposal 4) — for the query and up to three
    alternative phrasings written by the caller, fused by reciprocal rank. The answer is weak only when
    every phrasing is weak."""
    also = _opt(opts, "also")
    if isinstance(also, str):
        also = [a.strip() for a in also.split("|")]
    terms = [term] + [a for a in (also if isinstance(also, list) else []) if a and a.strip() and a.strip() != term][:3]
    if len(terms) == 1:
        return _hybrid_seeds_one(db, term, opts, n_seeds)
    from .vectors import RRF_K
    inner = {**opts, "also": None}
    runs = [_hybrid_seeds_one(db, t, inner, max(n_seeds, 10)) for t in terms]
    primary, pinfo = runs[0]
    if "error" in primary:
        return runs[0]
    score: dict = {}
    first: dict = {}
    infos = []
    for res, info in runs:
        if "error" in res:
            continue
        infos.append(info or {})
        for rank, r in enumerate(res.get("results") or []):
            score[r["path"]] = score.get(r["path"], 0.0) + 1.0 / (RRF_K + rank + 1)
            first.setdefault(r["path"], r)
    ranked = sorted(score, key=lambda p: -score[p])
    if latest_question(term):   # R-VAULT-010.C7 over the fused phrasings too
        ranked = latest_first(ranked, score.get, lambda p: first[p].get("type"), lambda p: first[p].get("updated"))
    ranked = ranked[:n_seeds]
    out = dict(primary)
    out["results"] = [first[p] for p in ranked]
    out["count"] = len(out["results"])
    out[LOG_ONLY] = {**primary.get(LOG_ONLY, {}), "matchesReturned": out["count"], "phrasings": terms}
    info = dict(pinfo or {})
    sims = [i.get("best_similarity") for i in infos if isinstance(i.get("best_similarity"), (int, float))]
    if sims:
        info["best_similarity"] = max(sims)
    if info.get("weak_match") and not all(i.get("weak_match") for i in infos):
        info.pop("weak_match", None)
    info["note"] = (info.get("note") or "") + f"; {len(terms)} phrasings fused by reciprocal rank"
    return out, info


def hybrid_search(db, term, opts=None):
    """`search --hybrid` (R-VAULT-007.C16, VP-43): the seeds of a hybrid `context`, without the expansion, in
    the shape of a `search` answer, so a check "is this already recorded?" finds notes worded differently.
    Without vectors it is the full-text list and `retrieval.note` says why. A handoff question is answered
    by `recency_search`, as both `search` and `context` do."""
    opts = opts or {}
    if recency_question(term):
        return search_signal(db, term, opts, recency_search(db, term, opts))
    limit = coalesce(_opt(opts, "limit"), 12)
    out, info = _hybrid_seeds(db, term, opts, js_slice_end(limit, max(FUSE_DEPTH, limit)))
    if "error" in out:
        return out
    results = out["results"]
    unmatched = [r["path"] for r in results if "terms_matched" not in r]
    if unmatched:   # notes only the vector list found: count the query's terms they hold, as `search` does
        counts = _terms_per_path(db, query_terms(term), unmatched, whole_terms(term))
        for r in results:
            r.setdefault("terms_matched", counts.get(r["path"], 0))
    if info["mode"] != "full-text":
        # The full-text pass judged its own list; here the best similarity decides (R-VAULT-014.C4).
        out.pop("weak_match", None)
        if results:
            out["hint"] = READ_HINT
        if info.get("weak_match"):
            out["weak_match"] = True
            out["hint"] = (f"Weak: the closest note by meaning scores {info['best_similarity']:.2f}, below the "
                           "weak-match level — the vault probably does not hold this. " + out["hint"])
    out["retrieval"] = info
    return out


def _hybrid_seeds_one(db, term, opts, n_seeds):
    from .vectors import RRF_K, thresholds
    levels = thresholds(db, _cfg_of(opts))   # per index and model; see vectors.thresholds
    VECTOR_FLOOR, WEAK_MATCH = levels["floor"], levels["weak"]
    fts = search(db, term, {**opts, "limit": max(FUSE_DEPTH, n_seeds), "latestOrder": False})
    if "error" in fts:
        return fts, None
    want = js_str(_opt(opts, "retrieval") or "hybrid").lower()   # text | vector | hybrid
    if want == "text":
        vec, mode = None, "full-text only: --retrieval text"
    else:
        vec, mode = _vector_list(db, term, opts)
    if want == "vector" and vec is None:
        return {**fts, "results": [], "count": 0, "hint": mode}, {"mode": "vector", "note": mode}
    if vec is None:
        out = dict(fts)
        if _opt(opts, "latestOrder") is not False:
            from .query_search import apply_latest
            out = apply_latest(out, term)
        out["results"] = out["results"][:n_seeds]
        out["count"] = len(out["results"])
        out[LOG_ONLY] = {**fts.get(LOG_ONLY, {}), "matchesReturned": out["count"]}
        info = {"mode": "full-text", "note": mode}
        if fts.get("weak_match"):
            info["weak_match"] = True
            info["note"] += "; no match covers more than one query term — the vault may not hold this"
        return out, info
    top_sim = vec[0][1][0] if vec else 0.0
    # A vector hit below the floor is not evidence of anything: without it, every question would
    # seed from the nearest note however unrelated (measured: absent topics still score 0.5–0.7).
    vec = [v for v in vec if v[1][0] >= VECTOR_FLOOR]
    fused: dict = {}
    fts_list = fts["results"] if want != "vector" else []
    weighted = fusion_mode(opts) == "weighted"
    n_terms = fts.get("terms") or 0
    if weighted and fts.get("weak_match"):
        # VP-8: a weak query's any-term hits share one generic word with it; they are not evidence.
        fts_list = [r for r in fts_list if r.get("terms_matched", 0) > 1]
    top_fts = max((r["score"] for r in fts_list), default=0) or 1
    for rank, r in enumerate(fts_list):
        w = 1.0
        if weighted:
            # VP-8: weight a full-text hit by how much of the query it covers and by its score
            # relative to the best full-text hit, so a decisive match outranks a loose neighbour.
            cover = (r.get("terms_matched", n_terms) / n_terms) if n_terms else 1.0
            w = cover * (0.5 + 0.5 * (r["score"] / top_fts))
        fused[r["path"]] = fused.get(r["path"], 0) + w / (RRF_K + rank + 1)
    for rank, (path, (sim, _)) in enumerate(vec[:FUSE_DEPTH * 2]):
        w = ((sim - VECTOR_FLOOR) / (1 - VECTOR_FLOOR)) * 2 if weighted else 1.0
        fused[path] = fused.get(path, 0) + w / (RRF_K + rank + 1)
    entities = []
    if want != "vector" and entity_mode(opts):
        entities = _entity_list(db, term, _eligible_paths(db, opts))[:FUSE_DEPTH]
        for rank, path in enumerate(entities):
            fused[path] = fused.get(path, 0) + 1.0 / (RRF_K + rank + 1)
    by_fts = {r["path"]: r for r in fts["results"]}
    vec_info = dict(vec)
    tier = _fusion_guard(fused, fts if want != "vector" else None, by_fts, vec_info, set(entities), WEAK_MATCH)
    # VP-8 (weighted only): ties broken by how many query terms a note covers.
    cover_of = {r["path"]: r.get("terms_matched", 0) for r in fts_list} if weighted else {}
    order = sorted(fused, key=lambda p: (tier.get(p, 0), -fused[p], -cover_of.get(p, 0), collation_key(p)))
    latest = None
    if latest_question(term):
        # R-VAULT-010.C7 (#37): near-ties within a tier, newest first, before the seeds are cut.
        meta = _rows_by_path(db, [p for p in order if p not in by_fts])
        def _field(p, key, col):
            r = by_fts.get(p)
            if r is not None:
                return r.get(key)
            m = meta.get(p)
            return (m[col] or "")[:10] if m and col == "updated_at" else (m[col] if m else None)
        before = order[:n_seeds]
        order = latest_first(order, fused.get, lambda p: _field(p, "type", "type"),
                             lambda p: _field(p, "updated", "updated_at"), group=lambda p: tier.get(p, 0))
        latest = {"order": LATEST_ORDER, "moved": sum(1 for a, b in zip(before, order) if a != b)}
    order = order[:n_seeds]
    reranked = _rerank(db, term, opts, fused, cover_of, vec_info, n_seeds)
    if reranked is not None:
        order = sorted(reranked, key=lambda p: tier.get(p, 0))   # stable: the reranker's order within a tier
        latest = None                                             # the reranker's order stands
    missing = [p for p in order if p not in by_fts]
    rows = _rows_by_path(db, missing)
    results = []
    for p in order:
        if p in by_fts:
            r = dict(by_fts[p])
        else:
            row = rows.get(p)
            if not row:
                continue
            r = {"path": p, "title": row["title"], "type": row["type"] or None, "project": row["project"] or None,
                 "projects": safe_json(row.get("projects")) or UNDEF, "status": row["status"], "confidence": row["confidence"], "tags": safe_json(row["tags"]),
                 "keywords": safe_json(row["keywords"]), "matched_tags": [], "summary": row["summary"],
                 "words": row["word_count"], "updated": (row["updated_at"] or "")[:10] or UNDEF, "score": 0}
        r["score"] = round_to(fused[p] * 100)
        if p in vec_info:
            sim, heading = vec_info[p]
            r["similarity"] = round_to(sim)
            if heading:
                r["section"] = heading
        results.append(r)
    out = dict(fts)
    out["results"] = results
    out["count"] = len(results)
    out[LOG_ONLY] = {**fts.get(LOG_ONLY, {}), "matchesReturned": len(results)}
    info = {"mode": "vector" if want == "vector" else "hybrid",
            "note": mode if want != "vector" else "vector only: notes ranked by best-chunk similarity",
            "best_similarity": round_to(top_sim)}
    if latest:
        out["recency"] = latest
        info["note"] += "; " + LATEST_ORDER
    if entities:
        info["note"] += f" + {len(entities)} note(s) named by the query"
    if top_sim < WEAK_MATCH:
        # R-VAULT-014.C4 (#38, VP-3): weak by the best similarity alone, an all-terms full-text match
        # included ("OS/2 Warp 4 Workplace Shell" matched every term at 0.33 and was absent). Until #38 an
        # all-terms match was never weak (the "combined" rule, VG_WEAK); with it, combined and similarity
        # became one rule and the switch went.
        fts_all = fts.get("match_mode") == "all terms" and bool(fts["results"])
        info["weak_match"] = True
        info["note"] += (f"; best similarity {top_sim:.2f} is below {WEAK_MATCH}"
                         + (" although a full-text match covers every term" if fts_all else "")
                         + " — the vault may not hold this")
    return out, info


def _fusion_guard(fused, fts, by_fts, vec_info, entities, weak_at) -> dict:
    """R-VAULT-014.C10, C11 (VP-8, VP-39): rank fusion treats both lists' ranks alike, so beside a
    decisive full-text match it filled ranks 2-3 with vector neighbours nothing supported. `fused` is
    edited in place; the answer is each candidate's tier (0 first, 1 after).

    - A full-text match covers every term: vector-only candidates (no full-text match, not named by
      the query) below the weak-match level leave the fusion.
    - None does: candidates at or above the weak-match level (vector-only or not) rank ahead of the
      rest, so a strong vector-only match is not buried under one-word full-text hits.
    Vector-only retrieval (`fts` None) is left alone."""
    if fts is None:
        return {}
    def vector_only(p):
        return p not in by_fts and p not in entities
    n_terms = fts.get("terms") or 0
    all_terms = bool(fts.get("results")) and (fts.get("match_mode") == "all terms" or any(
        n_terms and r.get("terms_matched", 0) >= n_terms for r in fts["results"]))
    if all_terms:
        for p in [p for p in fused if vector_only(p) and vec_info.get(p, (0.0, None))[0] < weak_at]:
            del fused[p]
        return {}
    return {p: 0 if vec_info.get(p, (0.0, None))[0] >= weak_at else 1 for p in fused}


RERANK_DEPTH = 20     # fused candidates the cross-encoder re-orders
_RERANKER: dict = {}


def _passage(cfg, path, heading=None, terms=(), limit=1500) -> str:
    """The text the cross-encoder judges: the title, then the section that best answers — the vector hit's
    section when there is one, else the section holding the most query terms — rather than the note's start."""
    from .frontmatter import parse_note
    try:
        with open(os.path.join(cfg["vault"], path), encoding="utf-8", errors="replace") as fh:
            parsed = parse_note(fh.read())
    except (OSError, KeyError):
        return path
    title = js_str(parsed["frontmatter"].get("title") or path.rsplit("/", 1)[-1][:-3])
    body = parsed["body"]
    parts = re.split(r"(?m)^(?=#{1,6}[ \t])", body)
    best = parts[0] if parts else body
    if heading:
        best = next((p for p in parts if re.match(r"#{1,6}[ \t]+" + re.escape(heading) + r"[ \t]*$", p.split("\n", 1)[0])), best)
    elif terms and len(parts) > 1:
        def hits(p):
            words = set(_WORD.findall(p[:6000].lower()))
            return sum(1 for t in terms if _found_in(t, words))
        best = max(parts, key=hits)
    return f"{title}\n{best}"[:limit]


_QUESTION = re.compile(r"\A\s*(?:what|why|how|when|where|which|who|is|are|does|do|can|should|could|would)\b", re.I)


def question_like(term) -> bool:
    """Route by question type: a natural-language question (six or more words, or a wh-/yes-no opener),
    not a literal token or a short keyword query — the cross-encoder helps the first and hurts the others."""
    t = trim(js_str(term))
    words = [w for w in re.split(S + "+", t) if w]
    if len(words) <= 2 and any(re.search(r"[^\w]", w.rstrip("?.,")) for w in words):
        return False
    return len(words) >= 6 or bool(_QUESTION.match(t)) or t.endswith("?")


def _rerank(db, term, opts, fused, cover_of, vec_info, n_seeds):
    """RAG review (cross-encoder reranking before graph expansion): re-order the top fused candidates by
    a cross-encoder's relevance to the question. None when the reranker is off or unavailable."""
    cfg = _opt(opts, "_cfg")
    if not isinstance(cfg, dict) or not fused or not question_like(term):
        return None
    from .vectors import EmbedderUnavailable, reranker
    key = id(cfg)
    if key not in _RERANKER:
        _RERANKER[key] = reranker(cfg)
    rr = _RERANKER[key]
    if rr is None:
        return None
    depth = max(RERANK_DEPTH, n_seeds * 2)
    cands = sorted(fused, key=lambda p: (-fused[p], -cover_of.get(p, 0), collation_key(p)))[:depth]
    terms = query_terms(term)
    docs = [_passage(cfg, p, (vec_info.get(p) or (None, None))[1], terms) for p in cands]
    try:
        scores = rr.rerank(js_str(term), docs)
    except EmbedderUnavailable:
        return None
    ranked = sorted(zip(cands, scores), key=lambda x: -x[1])
    return [p for p, _ in ranked][:n_seeds]


def context_seeds() -> int:
    """Direct matches in a default `context` answer (the rest of CONTEXT_LIMIT is graph expansion).
    VG_CONTEXT_SEEDS overrides it for measurement (RAG review: seeds vs expansion ablation)."""
    try:
        return max(1, int(os.environ.get("VG_CONTEXT_SEEDS") or 3))
    except ValueError:
        return 3


def fusion_mode(opts) -> str:
    """Hybrid fusion: "rrf" (plain reciprocal rank fusion, the default) or "weighted" (VP-8: each list
    weighted by its own confidence). VG_FUSION or the configuration's `fusion` chooses. Measured
    2026-11-15 on 131 answerable questions: hit@1 47 → 49, hit@5 70 → 73, MRR@10 0.434 → 0.460,
    in-answer 67 → 72, no query kind worse. Re-measured 2026-11-25 (same set, current index): hit@1 45 → 46,
    hit@5 68 → 71, MRR@10 0.423 → 0.443, in-answer 65 → 70 (paired bootstrap p≈0.06 for in-answer; partial
    questions hit@1 9 → 7); on five logged VP-8 queries two improve and two get worse. An idf-weighted variant
    measured clearly worse (hit@5 −9 against weighted) and was dropped. Opt-in until the developer decides."""
    cfg = _opt(opts, "_cfg")
    v = os.environ.get("VG_FUSION") or (cfg.get("fusion") if isinstance(cfg, dict) else None) or "rrf"
    return "weighted" if str(v).lower() == "weighted" else "rrf"


def context(db, term, opts=None):
    opts = opts or {}
    n_seeds = coalesce(_opt(opts, "seeds"), context_seeds())
    if recency_question(term) and js_str(_opt(opts, "retrieval") or "hybrid").lower() == "hybrid":
        hits = recency_search(db, term, opts, n_seeds)
        retrieval = {"mode": "recency", "note": "handoff question (VP-22): " + (hits.get("recency") or {}).get(
            "order", "newest first")}
    else:
        hits, retrieval = _hybrid_seeds(db, term, opts, n_seeds)
    if "error" in hits:
        return hits
    if not hits["results"]:
        return with_scope_notes(db, {"query": term, "seeds": [], "node_count": 0, "nodes": [], "edges": [],
                                     "hint": hits["hint"], "retrieval": retrieval, LOG_ONLY: hits[LOG_ONLY]}, opts)
    # Depth 1 / limit 10 by default: measured 42% precision at ~1.7k tokens against 29% at
    # ~3.4k for depth 2 / limit 25. Retrieval is iterative instead — when the first answer is
    # not enough, expand from the notes that were relevant (`vg neighborhood … --skip …`).
    graph = neighborhood(db, [r["path"] for r in hits["results"]], {
        "depth": coalesce(_opt(opts, "depth"), CONTEXT_DEPTH),
        "limit": coalesce(_opt(opts, "limit"), CONTEXT_LIMIT),
        "rel": _opt(opts, "rel"),
        "minRelevance": coalesce(_opt(opts, "minRelevance"), 0.15),
        "typedOnly": _opt(opts, "typedOnly"),
        "includeStale": _opt(opts, "includeStale"),
        "includeHubs": _opt(opts, "includeHubs"),
        "includeExcluded": _opt(opts, "includeExcluded"),
        "exclude": _opt(opts, "exclude"),
        "type": _opt(opts, "type"),
        "tag": _opt(opts, "tag"),
        "keyword": _opt(opts, "keyword"),
        "keywordExpand": _opt(opts, "keywordExpand"),
        "hopDecay": _opt(opts, "hopDecay"),
        "includeDaily": _opt(opts, "includeDaily"),
        "dailyDir": _opt(opts, "dailyDir"),
    })
    skipped = list(dict.fromkeys([*hits.get("hubs_skipped", []), *graph.get("hubs_skipped", [])]))[:10]
    out = {
        "query": term,
        # "any term" means no note matched every term and the OR fallback chose the seeds:
        # they may share one word with the question (SpecItOut#52).
        "match_mode": hits["match_mode"],
        "retrieval": retrieval,
        **({"recency": hits["recency"]} if hits.get("recency") else {}),
        "matches": hits["results"],
        "graph": {
            "node_count": graph.get("node_count", UNDEF),
            "nodes": graph.get("nodes", UNDEF),
            "edges": graph.get("edges", UNDEF),
        },
        "hint": ("The matches are direct hits; graph.nodes are supporting context ordered by relevance. "
                 "Read the top match before deriving anything — with `vg read <path> --section \"<section>\"` "
                 "when it names a section."),
    }
    if skipped:
        # Hubs are left out by default; say which, so a caller who wanted the map can ask.
        out["hubs_skipped"] = skipped
        out["hint"] += HUB_HINT
    returned = list(dict.fromkeys([*(m["path"] for m in hits["results"]),
                                   *(n["path"] for n in graph.get("nodes") or [])]))
    out["next"] = _round_two_command(returned, normalise_keywords(_opt(opts, "keyword")))
    out[LOG_ONLY] = hits[LOG_ONLY]
    return with_scope_notes(db, out, opts)


def _round_two_command(returned, keywords):
    """The iterative-retrieval round 2 (R-VAULT-030), ready to copy: the agent puts the paths
    it judged relevant in place of the placeholder. Live traffic showed agents re-phrasing
    instead of expanding, never once running round 2 (SpecItOut#45)."""
    import shlex
    parts = ["vg neighborhood <relevant paths>"]
    if keywords:
        parts.append(f"--keyword {shlex.quote(','.join(keywords))}")
    parts.append(f"--depth {CONTEXT_DEPTH} --limit {CONTEXT_LIMIT}")
    parts.append(f"--skip {shlex.quote(','.join(returned))}")
    return " ".join(parts)
