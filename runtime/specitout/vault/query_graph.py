"""Query engine, graph: shortest path and typed-relation routes (A-VAULT-3).

Imports query_util, query_search and query_read.
"""

from __future__ import annotations

import math

from .jscompat import UNDEF, coalesce, js_str, round_to, truthy
from .semantics import RELATES_TO_MAX_WEIGHT, inverse_rel, resolve_rel_filter
from .query_util import (
    HOP_DECAY, _opt, normalise_keywords, safe_json,
)
from .query_search import (
    _Scope, search, unknown_keyword_error, with_scope_notes,
)
from .query_read import (
    _title_of, resolve_path,
)


# ── path ─────────────────────────────────────────────────────────────────────


def find_path(db, src_input, dst_input, opts=None):
    opts = opts or {}
    src = resolve_path(db, src_input)
    dst = resolve_path(db, dst_input)
    max_hops = coalesce(_opt(opts, "maxHops"), 6)

    visited = {src: {"prev": None, "rel": None}}
    frontier = [src]
    hop = 0
    while _lt(hop, max_hops):
        nxt = []
        for node in frontier:
            neighbors = [
                *({**e, "rel": e["rel"]} for e in db.all("SELECT dst_path AS p, rel, weight FROM edges WHERE src_path = ?", node)),
                *({**e, "rel": inverse_rel(e["rel"])} for e in db.all("SELECT src_path AS p, rel, weight FROM edges WHERE dst_path = ?", node)),
            ]
            for n in neighbors:
                if n["p"] in visited:
                    continue
                visited[n["p"]] = {"prev": node, "rel": n["rel"], "weight": n["weight"]}
                if n["p"] == dst:
                    return _build_path(visited, dst, src)
                nxt.append(n["p"])
        if not nxt:
            break
        frontier = nxt
        hop += 1
    return {"src": src, "dst": dst, "error": f"No link path within {js_str(max_hops)} hops"}


def _lt(a, b):
    try:
        return a < b
    except TypeError:
        return False


def _build_path(visited, dst, src):
    steps = []
    cur = dst
    while cur and cur != src:
        entry = visited[cur]
        steps.insert(0, {"to": cur, "rel": entry["rel"], "weight": round_to(coalesce(entry.get("weight"), 0))})
        cur = entry["prev"]
    return {"src": src, "dst": dst, "hops": len(steps),
            "path": [s["to"] for s in [{"to": src, "rel": None}, *steps]], "steps": steps}


# ── route: connect two query-defined sets ────────────────────────────────────


ROUTE_MAX_HOPS = 4
# Measured on 8 topic pairs: routes weaker than this were almost all chains of relates-to
# through general notes — clutter, not connections. Pruned during the search, not after.
ROUTE_MIN_STRENGTH = 0.02
# Every link that touches an intermediate note must be at least this strong. Strength is a
# product, so without it one near-worthless link hides between two strong ones; measured on
# 8 topic pairs, 0.6 left only meaningful routes. A DIRECT source->target link has no
# intermediate and is governed by ROUTE_MIN_STRENGTH alone.
ROUTE_MIN_LINK = 0.6


def route(db, from_term, to_term, opts=None):
    """Strongest link paths from the notes matching one query to the notes matching another.

    `path` connects two named notes by fewest hops. `route` answers a different question —
    how does *this* area connect to *that* one — so both ends are search results, and the
    path maximises the product of edge relevance (the same weights, relates-to cap, hop
    decay and scope as expansion) rather than minimising hop count. It runs Dijkstra over
    cost = -ln(weight x hop decay) from every source seed at once.

    Each end is searched with its own scope (--from-keyword / --to-keyword, else --keyword).
    The traversal between them is NOT keyword-scoped: a route between two topics has to
    leave both. Hubs and exclusions still apply, so a route is never "both are under the
    same index page".
    """
    opts = opts or {}
    if not truthy(from_term) or not truthy(to_term):
        return {"error": "route requires two queries: vg route \"<from terms>\" \"<to terms>\""}
    unknown = unknown_keyword_error(db, _opt(opts, "keyword"), _opt(opts, "fromKeyword"),
                                    _opt(opts, "toKeyword"), _opt(opts, "viaKeyword"))
    if unknown:
        return unknown
    n_seeds = coalesce(_opt(opts, "seeds"), 5)
    k = coalesce(_opt(opts, "limit"), 3)
    max_hops = coalesce(_opt(opts, "depth"), ROUTE_MAX_HOPS)
    hop_decay = coalesce(_opt(opts, "hopDecay"), HOP_DECAY)
    max_cost = -math.log(max(coalesce(_opt(opts, "minStrength"), ROUTE_MIN_STRENGTH), 1e-9))
    # Per-link criteria. Strength is a product, so one near-worthless link can hide between
    # two strong ones; these apply to every step. --via-keyword applies to the notes BETWEEN
    # the ends (the ends are already scoped by their own searches).
    min_link = coalesce(_opt(opts, "minLink"), ROUTE_MIN_LINK)
    rel_filter = resolve_rel_filter(_opt(opts, "rel"))
    via_keywords = normalise_keywords(_opt(opts, "viaKeyword"))
    base = {key: v for key, v in opts.items() if key not in ("keyword", "limit", "seeds", "rel")}

    def ends(term, kw):
        hits = search(db, term, {**base, "keyword": coalesce(kw, _opt(opts, "keyword")), "limit": n_seeds})
        return [r["path"] for r in hits.get("results", [])]

    sources = ends(from_term, _opt(opts, "fromKeyword"))
    targets = set(ends(to_term, _opt(opts, "toKeyword")))
    if not sources or not targets:
        return {"from": from_term, "to": to_term, "sources": sources, "targets": sorted(targets),
                "routes": [], "hint": "One end matched nothing — widen that query or its keyword."}
    overlap = sorted(targets & set(sources))
    targets -= set(sources)

    scope = _Scope({**base, "keyword": UNDEF})
    import heapq
    best = {s: (0.0, None, None, 0) for s in sources}      # path -> (cost, prev, rel, hops)
    heap = [(0.0, s) for s in sources]
    heapq.heapify(heap)
    found = []
    while heap and len(found) < k:
        cost, cur = heapq.heappop(heap)
        if cost > best[cur][0]:
            continue
        if cur in targets:
            found.append(cur)
            continue            # a target ends its route; do not route through it
        hops = best[cur][3]
        if hops >= max_hops:
            continue
        for e in db.all("""SELECT e.dst_path AS p, e.rel, e.rel AS stated, e.weight, n.type, n.tags,
                                  n.keywords, n.status
                           FROM edges e JOIN nodes n ON n.path = e.dst_path WHERE e.src_path = ?""", cur) + \
                 [{**e, "rel": inverse_rel(e["rel"])} for e in db.all(
                     """SELECT e.src_path AS p, e.rel, e.rel AS stated, e.weight, n.type, n.tags,
                               n.keywords, n.status
                        FROM edges e JOIN nodes n ON n.path = e.src_path WHERE e.dst_path = ?""", cur)]:
            nxt = e["p"]
            if nxt not in targets and scope.skip(nxt, e["type"], e["tags"]):
                continue
            if rel_filter is not None and e["rel"] not in rel_filter and e["stated"] not in rel_filter:
                continue
            if via_keywords and nxt not in targets:
                kws = safe_json(e["keywords"])
                if not isinstance(kws, list) or not all(k in kws for k in via_keywords):
                    continue
            if e["status"] in ("superseded", "wrong") and not truthy(_opt(opts, "includeStale")):
                continue
            w = min(e["weight"], RELATES_TO_MAX_WEIGHT) if e["rel"] == "relates-to" else e["weight"]
            direct = hops == 0 and nxt in targets
            if w <= 0 or (w < min_link and not direct):
                continue
            c = cost - math.log(w * hop_decay)
            if c > max_cost:
                continue
            if nxt not in best or c < best[nxt][0]:
                best[nxt] = (c, cur, e["rel"], hops + 1)
                heapq.heappush(heap, (c, nxt))

    routes, titles = [], {}
    for t in found:
        chain, rels, cur = [t], [], t
        while best[cur][1] is not None:
            rels.insert(0, best[cur][2])
            cur = best[cur][1]
            chain.insert(0, cur)
        for pth in chain:
            titles.setdefault(pth, _title_of(db, pth))
        # Compact on purpose: a route is only worth its tokens if it is short to read.
        # "a --rel--> b --rel--> c", with each title given once in `titles`.
        routes.append({"strength": round_to(math.exp(-best[t][0])), "hops": len(rels),
                       "path": chain, "rels": rels})
    bridges = sorted({pth for r in routes for pth in r["path"][1:-1]})
    out = {"from": from_term, "to": to_term, "sources": sources, "targets": sorted(targets),
           "routes": routes, "bridges": bridges, "titles": titles}
    if overlap:
        out["in_both"] = overlap    # matched both queries: the connection needs no route
    if not routes:
        out["hint"] = (f"No route within {max_hops} hops at strength >= {round_to(math.exp(-max_cost))} through "
                       "non-hub, non-excluded notes. The areas may be unconnected — that is itself an answer.")
    return with_scope_notes(db, scope.report(out), opts, projects=False)
