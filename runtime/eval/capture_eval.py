#!/usr/bin/env python3
"""Capture-time similarity check, measured on the vault's own data (R-VAULT-046).

    capture_eval.py --pkg <runtime> --base-pkg <old runtime> --base-db <old index> --absent <retrieval.json>
                    [--store sqlite|postgres] [--n 20]

Cases, each written as a draft the check sees before the note exists (the source is excluded from the scan):
  present  a real near-duplicate pair already in the vault (note cosine ≥ 0.90): note A re-captured must
           name its twin B — what the check is for
  partial  note A's first section joined with two sections of an unrelated note: A should come back as a
           link suggestion (≥ 0.85) and must not be refused (< 0.95)
  new      a short note on a topic no note mentions (the verified-absent topics): must pass, no suggestion
Baseline: the policy's manual check, `search <title>` with the shipped code, finding the twin in its top 3.
"""
import argparse, json, os, random, subprocess, sys, time, statistics

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg"); ap.add_argument("--base-pkg"); ap.add_argument("--base-db"); ap.add_argument("--absent")
    ap.add_argument("--store", default="sqlite"); ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--levels", default="0.97,0.90,0.85", help="refuse,nearCopy,suggest for this index's model (0.13)")
    a = ap.parse_args()
    DUP, NEAR, SUG = (float(x) for x in a.levels.split(","))
    sys.path.insert(0, a.pkg)
    os.environ["VG_LOG_ENABLED"] = "0"
    if a.store == "postgres":
        os.environ["VG_STORE"] = "postgres"
    from specitout.config import load_config
    from specitout.vault.db import configure_store, open_db
    from specitout.vault.vectors import Embedder, similar_to_draft, similar_unlinked, chunk_note
    from specitout.vault.frontmatter import parse_note
    cfg = load_config({}); configure_store(cfg)
    db = open_db(cfg["db"], readonly=True, create=False)
    emb = Embedder(cfg)
    vault = cfg["vault"]
    def raw(p):
        with open(os.path.join(vault, p), encoding="utf-8", errors="replace") as fh: return fh.read()
    excluded = tuple((cfg.get("exclude") or {}).get("folders") or ())
    pairs = [p for p in emb.pairs(cfg["db"], NEAR, 1.01) if not p["a"].startswith(excluded) and not p["b"].startswith(excluded)] \
        if a.store == "sqlite" else __import__("specitout.vault.pgstore", fromlist=["x"]).note_pairs(db, NEAR, 1.01)
    pairs = [p for p in pairs if not p["a"].startswith(excluded) and not p["b"].startswith(excluded)]
    rnd = random.Random(7)
    present = rnd.sample(pairs, min(a.n, len(pairs)))
    notes = [r["path"] for r in db.all("SELECT path FROM nodes WHERE word_count BETWEEN 150 AND 2500")
             if not r["path"].startswith(excluded + ("DailyNotes/",))]
    cases = []
    for p in present:
        cases.append({"kind": "present", "contents": raw(p["a"]), "exclude": [p["a"]], "expect": p["b"], "pair_sim": p["score"]})
    for src in rnd.sample(notes, a.n):
        other = rnd.choice(notes)
        b1 = parse_note(raw(src))["body"].split("\n## ")
        b2 = parse_note(raw(other))["body"].split("\n## ")
        body = b1[0] + ("\n## " + b1[1] if len(b1) > 1 else "") + "".join("\n## " + x for x in b2[1:3])
        title = parse_note(raw(src))["frontmatter"].get("title") or src
        cases.append({"kind": "partial", "contents": f"---\ntitle: {json.dumps(str(title) + ' (follow-up)')}\n---\n{body}",
                      "exclude": [], "expect": src})
    for q in [x for x in json.load(open(a.absent)) if x["kind"] == "absent"]:
        cases.append({"kind": "new", "contents": f"---\ntitle: {json.dumps(q['query'])}\n---\n# {q['query']}\n\n{q['query']} "
                      f"Notes on {q['topic']}: setup, configuration options, common pitfalls and a worked example.\n",
                      "exclude": [], "expect": None})
    out = []
    for c in cases:
        t0 = time.perf_counter()
        hits, reason = similar_to_draft(cfg, c["contents"], exclude=c["exclude"], k=5, embedder=emb)
        ms = (time.perf_counter() - t0) * 1000
        hits = hits or []
        top = hits[0] if hits else {}
        out.append({"kind": c["kind"], "expect": c["expect"], "top": top.get("path"), "top_sim": top.get("similarity", 0),
                    "expect_rank": next((i + 1 for i, h in enumerate(hits) if h["path"] == c["expect"]), None),
                    "expect_sim": next((h["similarity"] for h in hits if h["path"] == c["expect"]), None), "ms": ms,
                    "title": parse_note(c["contents"])["frontmatter"].get("title"),
                    "top_title": (db.get("SELECT title FROM nodes WHERE path = ?", top["path"]) or {}).get("title")
                    if top.get("path") else None})
    emb.close(); db.close()
    def same_title(o):   # VP-5 alternative: refuse only when the draft's title is the near-copy's title
        norm = lambda t: " ".join(str(t or "").lower().split())
        return bool(o["top_title"]) and norm(o["title"]) == norm(o["top_title"])
    # baseline: title search with the shipped code
    base = subprocess.run([sys.executable, "-c", r'''
import json,sys,os
sys.path.insert(0, sys.argv[1]); os.environ["VG_LOG_ENABLED"]="0"
from specitout.config import load_config
from specitout.vault.db import open_db
from specitout.vault import query as Q
cfg = load_config({"db": sys.argv[2]}); db = open_db(sys.argv[2], readonly=True, create=False)
res = []
for t in json.loads(sys.stdin.read()):
    r = Q.search(db, str(t), {"exclude": cfg["exclude"], "dailyDir": cfg["dailyDir"], "limit": 4})
    res.append([x["path"] for x in r.get("results", [])])
print(json.dumps(res))''', a.base_pkg, a.base_db], input=json.dumps([o["title"] for o in out]), capture_output=True, text=True,
        env={**os.environ, "VG_EMBEDDER": "off"})
    base_rows = json.loads(base.stdout) if base.returncode == 0 else [[] for _ in out]
    report = {}
    for kind in ("present", "partial", "new"):
        rs = [(o, b) for o, b in zip(out, base_rows) if o["kind"] == kind]
        if not rs: continue
        o_ = [o for o, _ in rs]
        s = {"n": len(o_), "refused": sum(1 for o in o_ if o["top_sim"] >= DUP),
             "near_copy_note": sum(1 for o in o_ if o["top_sim"] >= NEAR),
             "suggested": sum(1 for o in o_ if o["top_sim"] >= SUG),
             "expected_suggested": sum(1 for o in o_ if (o["expect_sim"] or 0) >= SUG),
             "refused_0.95": sum(1 for o in o_ if o["top_sim"] >= 0.95),
             "refused_0.97": sum(1 for o in o_ if o["top_sim"] >= 0.97),
             "refused_0.95_same_title": sum(1 for o in o_ if o["top_sim"] >= 0.95 and same_title(o)),
             "refused_0.97_or_0.93_same_title": sum(1 for o in o_ if o["top_sim"] >= 0.97
                                                    or (o["top_sim"] >= 0.93 and same_title(o))),
             "suggested_0.85": sum(1 for o in o_ if o["top_sim"] >= 0.85),
             "top_sim_median": round(statistics.median(o["top_sim"] for o in o_), 3),
             "check_ms_median": round(statistics.median(o["ms"] for o in o_), 1)}
        if kind != "new":
            s.update({"expected_is_nearest": sum(1 for o in o_ if o["expect_rank"] == 1),
                      "expected_in_top5": sum(1 for o in o_ if o["expect_rank"]),
                      "expected_sim_median": round(statistics.median([o["expect_sim"] for o in o_ if o["expect_sim"]] or [0]), 3),
                      "baseline_title_search_top4": sum(1 for o, b in rs if o["expect"] in b[:4])})
        report[kind] = s
    print(json.dumps({"store": a.store, "report": report}, indent=1))

main()
