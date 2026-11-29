#!/usr/bin/env python3
"""Capture-time similarity levels for another embedding model, by rank match against bge-small (0.13).

    calibrate_capture_levels.py --ref <bge-small index> --db <other index> --model-dir DIR [--ref-model-dir DIR]

The near-copy refusal (0.97), the "link or supersede" note (0.90), the link suggestion (0.85) and the
curator's similar-pairs band were measured for bge-small-en-v1.5 (capture_eval.py, 2026-11-15). Another
model spreads note-to-note similarities differently. For each level this counts the note pairs at or above
it under bge-small, and returns the similarity of the pair of the same rank under the other model: the
level that flags as many pairs. Daily logs (one template, near-identical to each other) and excluded
folders are left out of both. Validate the result with capture_eval.py, which measures what a draft sees.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ["VG_LOG_ENABLED"] = "0"
from specitout.vault.vectors import Embedder      # noqa: E402

LEVELS = {"duplicate": 0.97, "nearCopy": 0.90, "suggest": 0.85}


def skip_set(db_path: str, excluded=("SAP/", "SAP-Private/", "SAP-Bridge/")) -> set:
    c = sqlite3.connect(db_path)   # not mode=ro: a WAL index without its -shm file cannot open read-only
    try:
        return {p for (p, t) in c.execute("SELECT path, type FROM nodes")
                if t == "daily" or p.startswith(excluded) or p.startswith("DailyNotes/")}
    finally:
        c.close()


def pair_scores(db_path: str, model_dir: str, need: int, start: float) -> list[float]:
    """Descending note-pair similarities, lowering the floor until at least `need` pairs are in."""
    emb = Embedder({}, {"command": os.path.expanduser("~/.specitout/bin/vg-embed"), "model": model_dir, "enabled": True})
    skip = skip_set(db_path)
    lo = start
    try:
        while True:
            ps = [p["score"] for p in emb.pairs(db_path, lo, 1.01) if p["a"] not in skip and p["b"] not in skip]
            if len(ps) >= need or lo <= 0.3:
                return sorted(ps, reverse=True)
            lo = round(lo - 0.05, 3)
    finally:
        emb.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--db", required=True)
    ap.add_argument("--model-dir", required=True)
    ap.add_argument("--ref-model-dir", default=os.path.expanduser("~/.specitout/models/bge-small-en-v1.5"))
    a = ap.parse_args()
    ref = pair_scores(a.ref, a.ref_model_dir, 0, min(LEVELS.values()))
    counts = {k: sum(1 for s in ref if s >= v) for k, v in LEVELS.items()}
    other = pair_scores(a.db, a.model_dir, max(counts.values()) + 1, 0.9)
    out = {}
    for k, n in counts.items():
        out[k] = round(other[n - 1], 3) if 0 < n <= len(other) else None
    print(json.dumps({"ref_pairs_at_level": counts, "levels": out,
                      "pairs": [out["nearCopy"], out["duplicate"]], "ref": a.ref, "db": a.db,
                      "model": os.path.basename(a.model_dir.rstrip("/"))}, indent=1))


if __name__ == "__main__":
    main()
