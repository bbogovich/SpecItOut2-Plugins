"""Paired bootstrap of per-query retrieval metrics: bootstrap.py rows-A.json rows-B.json [kind…]"""
import json, random, sys
a = {r["query"]: r for r in json.load(open(sys.argv[1]))}
b = {r["query"]: r for r in json.load(open(sys.argv[2]))}
kinds = set(sys.argv[3:]) or None
qs = [q for q in a if q in b and a[q]["kind"] != "absent" and (kinds is None or a[q]["kind"] in kinds)]
def m(r, k):
    rk = r["rank"]
    return {"hit1": 1.0 if rk == 1 else 0.0, "hit5": 1.0 if rk and rk <= 5 else 0.0,
            "mrr": 1 / rk if rk else 0.0, "in_answer": 1.0 if r.get("in_answer") else 0.0}[k]
rnd = random.Random(1)
for k in ("hit1", "hit5", "mrr", "in_answer"):
    d = [m(b[q], k) - m(a[q], k) for q in qs]
    obs = sum(d)
    boots = sorted(sum(rnd.choice(d) for _ in d) for _ in range(10000))
    lo, hi = boots[249], boots[9749]
    p = sum(1 for x in boots if x <= 0) / 10000 if obs > 0 else sum(1 for x in boots if x >= 0) / 10000
    wins, losses = sum(1 for x in d if x > 0), sum(1 for x in d if x < 0)
    print(f"{k:9} delta {obs:+.2f} (95% CI {lo:+.2f}..{hi:+.2f}) wins {wins} losses {losses} p~{p:.3f}  n={len(qs)}")
