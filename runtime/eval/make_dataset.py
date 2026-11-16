#!/usr/bin/env python3
"""Build the retrieval and capture evaluation set for the vault (R-VAULT-028), with a local LLM
writing every query and rewrite, so the author of the retrieval code never writes the test queries.

    make_dataset.py --db <index.sqlite> --out <dir> [--notes 60] [--capture 25] [--absent 60]
                    [--llm http://127.0.0.1:1235/v1/chat/completions] [--model qwen3.8-27b-mlx] [--seed 7]

Writes <out>/retrieval.json and <out>/capture.json. The data is derived from the private vault:
keep <out> outside any repository (default ~/.specitout/eval).

Retrieval cases (each with the target note, or none):
  exact     a rare literal token copied from the note (error text, flag, identifier) — chosen in code
  terms     2–4 search terms in an agent's own words, avoiding the note's distinctive wording
  question  a natural question the note answers, also avoiding its wording
  partial   a question about the note's subject plus a detail the note does not contain
  absent    a developer question on a technology no note mentions (verified by full-text count 0)
Capture cases:
  restated  the note's facts rewritten (a duplicate: should be refused or flagged)
  extended  the note's first point plus new related facts (partial overlap: should be linked, not refused)
  new       a note on an absent topic (should pass with no strong similarity)
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sqlite3
import sys
import time
import urllib.request

SKIP_PREFIX = ("SAP/", "SAP-Private/", "SAP-Bridge/", "DailyNotes/", "vault-log/")


def llm(url, model, prompt, max_tokens=3000):
    body = json.dumps({"model": model, "temperature": 0.4, "max_tokens": max_tokens,
                       "messages": [{"role": "system", "content": "You write evaluation data. Reply with one JSON object only."},
                                    {"role": "user", "content": prompt}],
                       "chat_template_kwargs": {"enable_thinking": False}}).encode()
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=600) as r:
                text = json.load(r)["choices"][0]["message"]["content"]
            text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
            m = re.search(r"\{.*\}", text, re.S)
            return json.loads(m.group(0))
        except Exception as err:
            print(f"  llm retry {attempt + 1}: {err}", file=sys.stderr)
            time.sleep(2)
    return None


def note_text(vault, path, limit=350):
    with open(os.path.join(vault, path), encoding="utf-8", errors="replace") as fh:
        raw = fh.read()
    body = re.sub(r"^---\n.*?\n---\n", "", raw, count=1, flags=re.S)
    body = re.sub(r"\n## Related\n.*", "", body, flags=re.S)
    words = body.split()
    return " ".join(words[:limit]), len(words)


def exact_token(con, body, path):
    """A literal token that is rare in the vault: backticked text or an identifier with digits/_/./:."""
    cands = re.findall(r"`([^`\n]{4,40})`", body) + re.findall(r"\b[\w.:/$-]*[\d_][\w.:/$-]*\b", body)
    for c in sorted(set(cands), key=len, reverse=True):
        c = c.strip()
        if len(c) < 5 or c.count(" ") > 3 or re.fullmatch(r"[\d.]+", c) or re.fullmatch(r"20\d\d-\d\d-\d\d", c):
            continue
        q = '"' + c.replace('"', "") + '"'
        try:
            n = con.execute("SELECT COUNT(*) FROM node_fts WHERE node_fts MATCH ?", (q,)).fetchone()[0]
        except sqlite3.Error:
            continue
        if 1 <= n <= 3:
            return c
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--vault", default=None)
    ap.add_argument("--out", default=os.path.expanduser("~/.specitout/eval"))
    ap.add_argument("--notes", type=int, default=60)
    ap.add_argument("--capture", type=int, default=25)
    ap.add_argument("--absent", type=int, default=60)
    ap.add_argument("--llm", default="http://127.0.0.1:1235/v1/chat/completions")
    ap.add_argument("--model", default="qwen3.8-27b-mlx")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--only", choices=["retrieval", "capture"], help="run one part; the other file is left as it is")
    a = ap.parse_args()
    con = sqlite3.connect(f"file:{a.db}?mode=ro&immutable=1", uri=True)
    vault = a.vault or con.execute("SELECT value FROM meta WHERE key='vault_path'").fetchone()[0]
    os.makedirs(a.out, exist_ok=True)
    rows = con.execute("SELECT path, title, type, word_count FROM nodes WHERE word_count >= 80 AND word_count <= 3000 "
                       "AND type IN ('memory','troubleshooting','reference','toolchain','decision','derived','concept','') "
                       "ORDER BY path").fetchall()
    rows = [r for r in rows if not r[0].startswith(SKIP_PREFIX)]
    rnd = random.Random(a.seed)
    sample = rnd.sample(rows, min(len(rows), a.notes + a.capture))
    ret_notes, cap_notes = sample[:a.notes], sample[a.notes:]

    retrieval, capture = [], []
    rpath, cpath = os.path.join(a.out, "retrieval.json"), os.path.join(a.out, "capture.json")
    from concurrent.futures import ThreadPoolExecutor
    pool = ThreadPoolExecutor(max_workers=a.workers)

    def gen_retrieval(item):
        path, title, typ, wc = item
        body, _ = note_text(vault, path, 220)
        return path, llm(a.llm, a.model, f"""A developer's knowledge note follows. Write search inputs that an AI agent who has NOT read
this note would type when it needs what the note says. Do not reuse the note's distinctive words or phrases
(no exact names from its title); describe the problem or need in other words.
Return JSON: {{"terms": "2 to 4 words only, like a search box entry", "question": "one natural question the note answers",
"partial": "one question about the same subject that ALSO asks for one detail the note does not contain"}}

TITLE: {title}
NOTE: {body}""")

    for i, (path, g) in enumerate(pool.map(gen_retrieval, ret_notes if a.only != "capture" else [])):
        body, _ = note_text(vault, path)
        tok = exact_token(con, body, path)
        if tok:
            retrieval.append({"kind": "exact", "query": tok, "target": path})
        if g:
            for k in ("terms", "question", "partial"):
                if isinstance(g.get(k), str) and g[k].strip():
                    retrieval.append({"kind": k, "query": g[k].strip(), "target": path})
        print(f"retrieval {i + 1}/{len(ret_notes)}", file=sys.stderr)
        json.dump(retrieval, open(rpath, "w"), indent=1)

    absent, tries = [], 0
    while a.only != "capture" and len(absent) < a.absent and tries < 8:
        tries += 1
        g = llm(a.llm, a.model, f"""Write 20 short questions a software developer might ask an AI assistant, each about a DIFFERENT
specific technology, product, protocol or standard (vary widely: databases, languages, cloud services,
hardware, file formats, networking, finance APIs, scientific libraries). Vary the style: some 2-4 word
searches, some full questions. Seed {a.seed + tries}.
Return JSON: {{"items": [{{"query": "...", "topic": "the one distinctive technology name, one word if possible"}}]}}""",
                max_tokens=5000)
        for it in (g or {}).get("items", []):
            topic = re.sub(r"[^\w.+-]", "", str(it.get("topic", "")))
            if not topic or not it.get("query"):
                continue
            n = con.execute("SELECT COUNT(*) FROM node_fts WHERE node_fts MATCH ?", ('"' + topic + '"',)).fetchone()[0]
            if n == 0 and all(x["topic"].lower() != topic.lower() for x in absent):
                absent.append({"kind": "absent", "query": it["query"].strip(), "topic": topic, "target": None})
        print(f"absent {len(absent)}", file=sys.stderr)
    if a.only != "capture":
        retrieval += absent[:a.absent]
        json.dump(retrieval, open(rpath, "w"), indent=1)

    def gen_capture(item):
        path, title, typ, wc = item
        body, _ = note_text(vault, path, 220)
        return path, llm(a.llm, a.model, f"""A developer's knowledge note follows. Produce two new notes as an AI agent would write them.
"restated": the SAME facts and conclusions rewritten in different words and a different order, as if another
agent re-discovered them independently (similar length, new title).
"extended": keeps only the note's first main point, briefly, then adds two or three NEW related facts that a
developer could plausibly find next (new title).
Return JSON: {{"restated": {{"title": "...", "body": "..."}}, "extended": {{"title": "...", "body": "..."}}}}

TITLE: {title}
NOTE: {body}""", max_tokens=5000)

    for i, (path, g) in enumerate(pool.map(gen_capture, cap_notes if a.only != "retrieval" else [])):
        if g:
            for k in ("restated", "extended"):
                v = g.get(k) or {}
                if v.get("title") and v.get("body"):
                    capture.append({"kind": k, "title": v["title"], "body": v["body"], "source": path})
        print(f"capture {i + 1}/{len(cap_notes)}", file=sys.stderr)
        json.dump(capture, open(cpath, "w"), indent=1)
    for it in absent[a.absent - 15 if len(absent) >= 15 else 0:][:15]:
        g = llm(a.llm, a.model, f"""Write a short developer knowledge note (120-200 words) that answers: {it['query']}
Return JSON: {{"title": "...", "body": "..."}}""", max_tokens=3000)
        if g and g.get("title") and g.get("body"):
            capture.append({"kind": "new", "title": g["title"], "body": g["body"], "source": None, "topic": it["topic"]})
        json.dump(capture, open(cpath, "w"), indent=1)
    print(json.dumps({"retrieval": len(retrieval), "capture": len(capture), "out": a.out}))


if __name__ == "__main__":
    main()
