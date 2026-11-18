"""Relational question class (RAG review, 2026-11-16): ask about note A in its own words (first meaningful line), expect the
note B it links to with a typed, strong relation to be in the default context answer.
usage: relational_eval.py PKG IDX [n]   (env switches apply)"""
import json, os, random, sys, statistics
sys.path.insert(0, sys.argv[1]); os.environ["VG_LOG_ENABLED"] = "0"
from specitout.config import load_config
from specitout.vault import db as D, query as Q
from specitout.vault.semantics import is_hub
from specitout.vault.vectors import Embedder
idx = sys.argv[2]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 80
cfg = load_config({"db": idx}); cfg["db"] = idx; D.configure_store(cfg)
db = D.open_db(idx, readonly=True, create=False)
def ok(p):
    r = db.get("SELECT type, tags, summary, word_count, status FROM nodes WHERE path = ?", p)
    return r and r["status"] == "active" and r["word_count"] >= 120 and len((r["summary"] or "").split()) >= 8 \
        and not is_hub(p, r["type"], json.loads(r["tags"] or "[]")) and not p.startswith(("SAP", "DailyNotes"))
edges = db.all("SELECT src_path, dst_path, rel, weight FROM edges WHERE annotated = 1 AND weight >= 0.7 "
               "AND rel NOT IN ('relates-to') AND src_path <> dst_path ORDER BY src_path, dst_path")
edges = [e for e in edges if ok(e["src_path"]) and ok(e["dst_path"])]
cases = random.Random(11).sample(edges, min(n, len(edges)))
emb = Embedder(cfg)
opts = {"exclude": cfg["exclude"], "dailyDir": cfg["dailyDir"], "_cfg": cfg, "_embedder": emb}
hit_b = hit_a = 0; toks = []
for e in cases:
    q = db.get("SELECT summary FROM nodes WHERE path = ?", e["src_path"])["summary"][:200]
    out = Q.context(db, q, dict(opts))
    paths = {m["path"] for m in out.get("matches", [])} | {x["path"] for x in (out.get("graph", {}).get("nodes") or [])}
    hit_a += e["src_path"] in paths; hit_b += e["dst_path"] in paths
    from specitout.vault.jscompat import dumps as jdumps; toks.append(len(jdumps(out)) // 4)
print(json.dumps({"cases": len(cases), "asked_note_in_answer": hit_a, "linked_note_in_answer": hit_b,
                  "tokens_median": statistics.median(toks)}))
emb.close()
