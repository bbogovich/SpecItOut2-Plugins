"""`context --brief`: the part of a context answer an agent acts on (vault assessment 2026-11-18).

A full answer was about 7 KB of JSON (~1.8k tokens; median 2,237 on the evaluation set), and most of it
was not read: the edge list repeats every link between returned notes, the graph repeats the matches at
depth 0, and each match carries tags, keywords, word counts and scores. The brief form keeps what decides
the next step — which note, which section, what it says, how it was reached, and whether the match is
weak — and drops the rest. The query log still records the full result, so feedback, curation and the
analysis app see everything.

Chosen with `--brief`, VG_BRIEF=1, or `contextFormat: "brief"` in the configuration.
"""
from __future__ import annotations

import os

SUMMARY_MAX = 220
CONTEXT_SUMMARY_MAX = 140


def wants_brief(cfg, flags) -> bool:
    if str(flags.get("brief")).lower() in ("true", "1", "yes", "on") or flags.get("brief") is True:
        return True
    if os.environ.get("VG_BRIEF", "").lower() in ("1", "true", "yes", "on"):
        return True
    return isinstance(cfg, dict) and str(cfg.get("contextFormat") or "").lower() == "brief"


def _cut(text, n):
    t = " ".join(str(text or "").split())
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def _restates(summary, title) -> bool:
    """A summary that is only the title again ("Decision: <title>", or a cut-off copy of it)."""
    s = " ".join(str(summary or "").split())
    for prefix in ("Decision: ", "Symptom: "):
        s = s.removeprefix(prefix)
    s = s.rstrip("…. ")
    return not s or (bool(title) and title.startswith(s))


def _via(via):
    """"A.md --has-part-->" → "has-part from A"."""
    if not via:
        return None
    src, _, rest = str(via).partition(" --")
    rel = rest.split("-->")[0] if "-->" in rest else rest
    return f"{rel} from {src.rsplit('/', 1)[-1].removesuffix('.md')}" if rel else str(via)


def brief_context(result: dict) -> dict:
    out = {"queryId": result.get("queryId"), "query": result.get("query")}
    ret = dict(result.get("retrieval") or {})
    if ret:
        out["retrieval"] = {k: ret[k] for k in ("mode", "best_similarity", "weak_match") if k in ret}
        if ret.get("weak_match"):
            out["retrieval"]["note"] = ret.get("note")
    matches = []
    for m in result.get("matches") or []:
        e = {"path": m.get("path"), "title": m.get("title")}
        if m.get("type"):
            e["type"] = m["type"]
        if m.get("status") and m["status"] != "active":
            e["status"] = m["status"]
        if m.get("confidence"):
            e["confidence"] = m["confidence"]
        title = " ".join(str(m.get("title") or "").split())
        if m.get("section") and m["section"].strip() != title:   # a memory note's first section is its title
            e["section"] = m["section"]
        if m.get("similarity") is not None:
            e["similarity"] = m["similarity"]
        if not _restates(m.get("summary"), title):
            e["summary"] = _cut(m.get("summary"), SUMMARY_MAX)
        matches.append(e)
    # The scope actually used and a scope warning change how the matches read (R-VAULT-010.C3, #40).
    if result.get("scope"):
        out["scope"] = result["scope"]
    if result.get("warning"):
        out["warning"] = result["warning"]
    out["matches"] = matches
    seen = {m["path"] for m in matches}
    linked = []
    for n in (result.get("graph") or {}).get("nodes") or []:
        if n.get("path") in seen or not n.get("depth"):
            continue
        e = {"path": n["path"], "title": n.get("title")}
        v = _via(n.get("via"))
        if v:
            e["via"] = v
        if n.get("summary") and not _restates(n["summary"], " ".join(str(n.get("title") or "").split())):
            e["summary"] = _cut(n["summary"], CONTEXT_SUMMARY_MAX)
        linked.append(e)
    out["linked"] = linked
    if result.get("hubs_skipped"):
        out["hubs_skipped"] = result["hubs_skipped"]
    if not matches and result.get("hint"):
        out["hint"] = result["hint"]
    else:
        out["hint"] = ("Read a match by its section: sio-vault read <path> --section \"<section>\". "
                       "Then report: sio-vault feedback <queryId> --question … --useful <note> | --none.")
    if result.get("next"):
        out["next"] = result["next"]
    return out
