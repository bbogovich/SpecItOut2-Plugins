#!/usr/bin/env python3
"""Generate retrieval keys (summary, questions, queries, aliases) per vault note with a local LLM.

Standalone: Python 3.9+ standard library only, no vault or runtime needed. Input is the notes.jsonl
written by enrich_export.py; the prompts come from vault-question-generate.md (its "System prompt" and
"User prompt template" fenced blocks). Talks to any OpenAI-compatible server (LM Studio by default).

    enrich_questions.py --notes notes.jsonl --prompt vault-question-generate.md \
        --model qwen3.6-35b-a3b-splash --out questions.jsonl [--workers 4] [--limit N] \
        [--url http://127.0.0.1:1234/v1/chat/completions]

Resumable: a note whose (path, hash) already has a record in --out is skipped, so rerun the same command
after an interruption. Failures go to <out>.errors.jsonl and are retried on the next run.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request

MAX_BODY = 12000
HEADING = re.compile(r"^#{1,6}\s+.+$", re.M)

SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "questions": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 5},
        "queries": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 3},
        "aliases": {"type": "array", "items": {"type": "string"}, "maxItems": 8},
    },
    "required": ["summary", "questions", "queries", "aliases"],
    "additionalProperties": False,
}


def load_prompts(md_path):
    text = open(md_path, encoding="utf-8").read()

    def block(heading):
        m = re.search(r"^##\s+" + re.escape(heading) + r"\s*$(.*?)^```text\n(.*?)^```", text, re.M | re.S)
        if not m:
            sys.exit(f"{md_path}: no ```text block under '## {heading}'")
        return m.group(2).rstrip("\n")
    return block("System prompt"), block("User prompt template")


def body_for(note):
    body = note.get("body", "")
    if len(body) <= MAX_BODY:
        return body
    heads = "\n".join(HEADING.findall(body))
    return body[:MAX_BODY] + "\n\n[… note cut; all headings of the note:]\n" + heads


def fill(template, note):
    vals = {k: note.get(k) or "" for k in ("path", "title", "type", "project", "keywords")}
    vals["body"] = body_for(note)
    out = template
    for k, v in vals.items():
        out = out.replace("{" + k + "}", str(v))
    return out


def clean(obj):
    def strs(xs, n):
        seen, out = set(), []
        for x in xs or []:
            x = " ".join(str(x).split())
            if x and x.lower() not in seen:
                seen.add(x.lower())
                out.append(x)
        return out[:n]
    s = " ".join(str(obj.get("summary", "")).split())
    q, k, a = strs(obj.get("questions"), 5), strs(obj.get("queries"), 3), strs(obj.get("aliases"), 8)
    if not s or not q:
        raise ValueError("empty summary or questions")
    return {"summary": s, "questions": q, "queries": k, "aliases": a}


def call(url, model, system, user, timeout, structured, max_tokens):
    body = {"model": model, "temperature": 0.3, "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "reasoning_effort": "none"}
    if structured:
        body["response_format"] = {"type": "json_schema",
                                   "json_schema": {"name": "keys", "strict": True, "schema": SCHEMA}}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        resp = json.loads(r.read())
    choice = resp["choices"][0]
    msg = choice["message"]
    if not (msg.get("content") or "").strip() and choice.get("finish_reason") == "length":
        raise ValueError("reply cut at --max-tokens (a thinking model spent it on reasoning); raise --max-tokens")
    txt = (msg.get("content") or "").strip()
    txt = re.sub(r"\A.*?</think>\s*", "", txt, flags=re.S)        # a model that thinks anyway
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        raise ValueError("no JSON object in reply: " + txt[:200])
    return clean(json.loads(m.group(0))), resp.get("usage") or {}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--notes", required=True)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--url", default="http://127.0.0.1:1234/v1/chat/completions")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--max-tokens", type=int, default=4000, help="reply budget, reasoning included")
    ap.add_argument("--no-structured", action="store_true", help="server lacks response_format json_schema")
    a = ap.parse_args()

    system, template = load_prompts(a.prompt)
    out_path = os.path.expanduser(a.out)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    done = set()
    if os.path.exists(out_path):
        for line in open(out_path, encoding="utf-8"):
            try:
                r = json.loads(line)
                done.add((r["path"], r["hash"]))
            except (ValueError, KeyError):
                pass
    notes = [json.loads(l) for l in open(os.path.expanduser(a.notes), encoding="utf-8") if l.strip()]
    todo = [n for n in notes if (n["path"], n["hash"]) not in done]
    if a.limit:
        todo = todo[:a.limit]
    print(f"{len(notes)} notes, {len(done)} done, {len(todo)} to do, model {a.model}, {a.workers} workers",
          flush=True)

    lock = threading.Lock()
    stats = {"ok": 0, "err": 0, "pt": 0, "ct": 0}
    t_start = time.time()

    def work(note):
        user = fill(template, note)
        last = None
        for attempt in range(a.retries + 1):
            t0 = time.time()
            try:
                keys, usage = call(a.url, a.model, system, user, a.timeout, not a.no_structured, a.max_tokens)
                rec = {"path": note["path"], "hash": note["hash"], "model": a.model, **keys,
                       "prompt_tokens": usage.get("prompt_tokens"),
                       "completion_tokens": usage.get("completion_tokens"),
                       "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                       "seconds": round(time.time() - t0, 2), "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
                with lock:
                    with open(out_path, "a", encoding="utf-8") as fh:
                        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    stats["ok"] += 1
                    stats["pt"] += usage.get("prompt_tokens") or 0
                    stats["ct"] += usage.get("completion_tokens") or 0
                return
            except (urllib.error.URLError, ValueError, KeyError, TimeoutError, OSError) as err:
                last = err
                time.sleep(2 * (attempt + 1))
        with lock:
            stats["err"] += 1
            with open(out_path + ".errors.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"path": note["path"], "error": str(last)[:500]}) + "\n")

    with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(work, n) for n in todo]
        for i, _ in enumerate(cf.as_completed(futs), 1):
            if i % 10 == 0 or i == len(todo):
                el = time.time() - t_start
                eta = el / i * (len(todo) - i)
                print(f"{i}/{len(todo)} ok {stats['ok']} err {stats['err']} | {el/60:.1f} min, "
                      f"eta {eta/60:.0f} min | tokens in {stats['pt']} out {stats['ct']}", flush=True)
    print(json.dumps({"done": stats["ok"], "errors": stats["err"], "minutes": round((time.time() - t_start) / 60, 1),
                      "prompt_tokens": stats["pt"], "completion_tokens": stats["ct"], "out": out_path}))


if __name__ == "__main__":
    main()
