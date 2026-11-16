"""Retrieval-improvement proposals: an append-only ledger kept in a file, not the index database, because
the index is derived and may be dropped and rebuilt at any time.

    <analysisDir>/proposals.jsonl   one event per line (default ~/.specitout/analysis)

Events: proposed · seen (the same proposal raised again, with new evidence) · status (open → accepted |
rejected | done, with a note) · assessment (one analysis run: what was measured and its verdict).
`list` folds the events into the current proposals, so repeated findings aggregate over time instead of
piling up as duplicates.

    sio-vault proposals add --title T --area A --proposal P [--evidence "<query> → <observation>"]…
                            [--query-id ID]… [--impact high|medium|low] [--id PROPOSAL-ID]
    sio-vault proposals status <ID> --set open|accepted|rejected|done [--note N]
    sio-vault proposals assess --summary S [--queries N] [--useful N] [--weak N] [--source app|agent|eval]
    sio-vault proposals list [--status S] [--area A] · show <ID> · runs [--limit N]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re

AREAS = ("ranking", "vectors", "chunking", "scope", "metadata", "capture", "curation", "policy", "performance", "other")
STATUSES = ("open", "accepted", "rejected", "done")


def ledger_dir(cfg: dict) -> str:
    return os.path.expanduser(cfg.get("analysisDir") or os.path.join("~", ".specitout", "analysis"))


def _path(cfg):
    d = ledger_dir(cfg)
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "proposals.jsonl")


def _now():
    return dt.datetime.now().isoformat(timespec="seconds")


def _events(cfg):
    p = _path(cfg)
    if not os.path.exists(p):
        return []
    out = []
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return out


def _append(cfg, event):
    with open(_path(cfg), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, ensure_ascii=False) + "\n")
    return event


def _key(title):
    return " ".join(re.findall(r"[a-z0-9]+", title.lower()))


def fold(events) -> dict:
    props: dict = {}
    for e in events:
        pid = e.get("id")
        if e.get("event") == "proposed":
            props[pid] = {"id": pid, "title": e["title"], "area": e.get("area", "other"), "proposal": e.get("proposal", ""),
                          "impact": e.get("impact"), "status": "open", "raised": 1, "first": e["ts"], "last": e["ts"],
                          "evidence": list(e.get("evidence") or []), "queryIds": list(e.get("queryIds") or []),
                          "history": [], "by": e.get("by")}
        elif pid in props and e.get("event") == "seen":
            p = props[pid]
            p["raised"] += 1
            p["last"] = e["ts"]
            p["evidence"] += e.get("evidence") or []
            p["queryIds"] += e.get("queryIds") or []
            if e.get("proposal"):
                p["proposal"] = e["proposal"]
        elif pid in props and e.get("event") == "status":
            props[pid]["status"] = e["status"]
            props[pid]["history"].append({"ts": e["ts"], "status": e["status"], "note": e.get("note"), "by": e.get("by")})
    return props


def add(cfg, title, area, proposal, evidence=(), query_ids=(), impact=None, pid=None, by=None):
    if not title or not proposal:
        raise ValueError("proposals add needs --title and --proposal")
    area = area if area in AREAS else "other"
    props = fold(_events(cfg))
    match = props.get(pid) if pid else next((p for p in props.values() if _key(p["title"]) == _key(title)), None)
    if match:
        _append(cfg, {"ts": _now(), "event": "seen", "id": match["id"], "evidence": list(evidence),
                      "queryIds": list(query_ids), "proposal": proposal if proposal != match["proposal"] else None,
                      "by": by})
        return {"status": "aggregated", "id": match["id"], "raised": match["raised"] + 1}
    n = 1 + max([int(p["id"].split("-")[1]) for p in props.values() if re.fullmatch(r"VP-\d+", p["id"])] or [0])
    new_id = f"VP-{n}"
    _append(cfg, {"ts": _now(), "event": "proposed", "id": new_id, "title": title, "area": area, "proposal": proposal,
                  "impact": impact, "evidence": list(evidence), "queryIds": list(query_ids), "by": by})
    return {"status": "proposed", "id": new_id}


def set_status(cfg, pid, status, note=None, by=None):
    if status not in STATUSES:
        raise ValueError(f"status must be one of {', '.join(STATUSES)}")
    if pid not in fold(_events(cfg)):
        raise ValueError(f"no proposal {pid}")
    _append(cfg, {"ts": _now(), "event": "status", "id": pid, "status": status, "note": note, "by": by})
    return {"status": "updated", "id": pid, "now": status}


def assess(cfg, summary, queries=None, useful=None, weak=None, source=None, by=None):
    if not summary:
        raise ValueError("proposals assess needs --summary")
    ev = {"ts": _now(), "event": "assessment", "id": None, "summary": summary, "queries": queries, "useful": useful,
          "weak": weak, "source": source, "by": by}
    _append(cfg, ev)
    return {"status": "recorded", "ts": ev["ts"]}


def listing(cfg, status=None, area=None):
    props = sorted(fold(_events(cfg)).values(), key=lambda p: (STATUSES.index(p["status"]), -p["raised"], p["id"]))
    rows = [{k: p[k] for k in ("id", "title", "area", "impact", "status", "raised", "first", "last")}
            | {"evidence": len(p["evidence"])} for p in props
            if (not status or p["status"] == status) and (not area or p["area"] == area)]
    return {"ledger": _path(cfg), "count": len(rows), "proposals": rows,
            "by_status": {s: sum(1 for p in props if p["status"] == s) for s in STATUSES}}


def show(cfg, pid):
    p = fold(_events(cfg)).get(pid)
    if not p:
        raise ValueError(f"no proposal {pid}")
    return p


def runs(cfg, limit=20):
    rs = [e for e in _events(cfg) if e.get("event") == "assessment"]
    return {"count": len(rs), "runs": rs[-limit:][::-1]}
