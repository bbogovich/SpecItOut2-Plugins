"""Enrichment keys (doc2query): retrieval keys per note, written by a local LLM (SIO-Vault 0.13).

For each note, a one-sentence summary, 3–5 questions, 3 short queries and up to 8 aliases the note never
uses. They are stored in the index's key file (vectors.keys_file: `<index>-keys.jsonl` by default), never in
the notes, and the indexer adds them as extra chunks and full-text terms. Measured in the 2026-11-28
efficacy analysis: with arctic-embed-m, answer-in-top-3 on 233 real queries 72.5 → 77.7 (x2).

    sio-vault enrich status                      notes with current, stale and missing keys
    sio-vault enrich [--limit N] [--path P …]    generate missing and stale keys, then reindex those notes
                     [--workers N] [--model M] [--auto] [--quiet]

The model runs on an OpenAI-compatible local server (LM Studio by default). Note text is private: the
server must be on this machine (loopback) unless `enrichment.allowRemote` is true. Read-only areas and
daily logs are never sent. `--auto` (used after a capture and at session start) only uses a model that is
already loaded, so it never makes the server load one; without one it does nothing.

Configuration (`enrichment` in ~/.claude/specitout.json):
    file         key file ("off" disables keys)            default <index>-keys.jsonl
    url          chat-completions endpoint                 default http://127.0.0.1:1234/v1/chat/completions
    models       model ids, in order of preference         default qwen/qwen3.8-27b, google/gemma-4-31b-qat
    workers      parallel requests                         default 4
    auto         generate after captures / at session start  default true
    allowRemote  allow a non-loopback url                  default false
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

MAX_BODY = 12000
HEADING = re.compile(r"^#{1,6}\s+.+$", re.M)
MARK = re.compile(r"\A\[VAULT-START [^\]]*\]\n?|\n?\[VAULT-END [^\]]*\]\Z")
DEFAULT_URL = "http://127.0.0.1:1234/v1/chat/completions"
DEFAULT_MODELS = ["qwen/qwen3.8-27b", "google/gemma-4-31b-qat"]   # the x2 keys were written by the first
LOCK = os.path.expanduser("~/.specitout/enrich.lock")
LOCK_STALE_S = 6 * 3600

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


class EnrichError(Exception):
    pass


def config(cfg: dict) -> dict:
    e = dict((cfg or {}).get("enrichment") or {}) if isinstance((cfg or {}).get("enrichment"), dict) else {}
    models = e.get("models") or ([e["model"]] if e.get("model") else DEFAULT_MODELS)
    return {"url": os.environ.get("VG_ENRICH_URL") or e.get("url") or DEFAULT_URL,
            "models": [str(m) for m in (models if isinstance(models, list) else [models])],
            "workers": int(e.get("workers") or 4), "auto": e.get("auto", True) not in (False, "false", "off", 0),
            "allowRemote": bool(e.get("allowRemote")), "timeout": int(e.get("timeout") or 600),
            "maxTokens": int(e.get("maxTokens") or 4000)}


def _check_url(conf: dict) -> None:
    host = (urllib.parse.urlparse(conf["url"]).hostname or "").lower()
    if host not in ("127.0.0.1", "localhost", "::1") and not conf["allowRemote"]:
        raise EnrichError(f"enrichment.url {conf['url']} is not on this machine; note text is private. "
                          "Set enrichment.allowRemote to true only for a server you control.")


def _server_root(url: str) -> str:
    p = urllib.parse.urlparse(url)
    return f"{p.scheme}://{p.netloc}"


def _get_json(url: str, timeout: float):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read())


def pick_model(conf: dict, loaded_only: bool) -> str:
    """The first configured model the server offers (with loaded_only, one it has loaded now)."""
    root = _server_root(conf["url"])
    try:
        offered = {m["id"] for m in _get_json(root + "/v1/models", 3).get("data", [])}
    except (urllib.error.URLError, OSError, ValueError) as err:
        raise EnrichError(f"no model server at {root} ({err})")
    if loaded_only:
        try:   # LM Studio's own API reports load state; other servers list only what they serve
            states = {m["id"]: m.get("state") for m in _get_json(root + "/api/v0/models", 3).get("data", [])}
            offered = {m for m in offered if states.get(m, "loaded") == "loaded"}
        except (urllib.error.URLError, OSError, ValueError):
            pass
    for m in conf["models"]:
        if m in offered:
            return m
    raise EnrichError(f"none of {', '.join(conf['models'])} is {'loaded' if loaded_only else 'offered'} at {root}")


def load_prompts() -> tuple[str, str]:
    with open(os.path.join(os.path.dirname(__file__), "enrich_prompt.md"), encoding="utf-8") as fh:
        text = fh.read()

    def block(heading):
        m = re.search(r"^##\s+" + re.escape(heading) + r"\s*$(.*?)^```text\n(.*?)^```", text, re.M | re.S)
        return m.group(2).rstrip("\n")
    return block("System prompt"), block("User prompt template")


def _body_for(body: str) -> str:
    if len(body) <= MAX_BODY:
        return body
    return body[:MAX_BODY] + "\n\n[… note cut; all headings of the note:]\n" + "\n".join(HEADING.findall(body))


def _fill(template: str, note: dict) -> str:
    out = template
    for k in ("path", "title", "type", "project", "keywords"):
        out = out.replace("{" + k + "}", str(note.get(k) or ""))
    return out.replace("{body}", _body_for(note.get("body") or ""))


def _clean(obj: dict) -> dict:
    def strs(xs, n):
        seen, out = set(), []
        for x in xs or []:
            x = " ".join(str(x).split())
            if x and x.lower() not in seen:
                seen.add(x.lower())
                out.append(x)
        return out[:n]
    s = " ".join(str(obj.get("summary", "")).split())
    q = strs(obj.get("questions"), 5)
    if not s or not q:
        raise ValueError("empty summary or questions")
    return {"summary": s, "questions": q, "queries": strs(obj.get("queries"), 3), "aliases": strs(obj.get("aliases"), 8)}


def _call(conf: dict, model: str, system: str, user: str) -> tuple[dict, dict]:
    body = {"model": model, "temperature": 0.3, "max_tokens": conf["maxTokens"], "reasoning_effort": "none",
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "keys", "strict": True, "schema": SCHEMA}}}
    req = urllib.request.Request(conf["url"], data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=conf["timeout"]) as r:
        resp = json.loads(r.read())
    choice = resp["choices"][0]
    txt = re.sub(r"\A.*?</think>\s*", "", (choice["message"].get("content") or "").strip(), flags=re.S)
    if not txt and choice.get("finish_reason") == "length":
        raise ValueError("reply cut at maxTokens")
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        raise ValueError("no JSON object in reply")
    return _clean(json.loads(m.group(0))), resp.get("usage") or {}


# ── which notes need keys ─────────────────────────────────────────────────────

def _eligible(db, cfg: dict, paths=None) -> list[dict]:
    from .semantics import is_hub
    skip = tuple(cfg.get("readOnlyPrefixes") or ()) + tuple((cfg.get("exclude") or {}).get("folders") or ()) \
        + ((cfg.get("dailyDir") or "DailyNotes").rstrip("/") + "/",)
    rows = db.all("SELECT path, title, type, project, keywords, tags, content_hash FROM nodes ORDER BY path")
    want = set(paths) if paths else None
    out = []
    for r in rows:
        if want is not None and r["path"] not in want:
            continue
        if r["path"].startswith(skip) or r["type"] == "daily":
            continue
        try:
            tags = json.loads(r["tags"] or "[]")
        except ValueError:
            tags = []
        if is_hub(r["path"], r["type"], tags):
            continue          # hubs get no vectors (VP-10), so no keys either
        out.append(dict(r))
    return out


def _records(path: str | None) -> dict:
    from .vectors import load_keys
    return load_keys(path) if path and os.path.isfile(path) else {}


def status(db, cfg: dict) -> dict:
    from .vectors import keys_file
    kf = keys_file(cfg)
    if not kf:
        return {"keys": "off"}
    have = _records(kf)
    notes = _eligible(db, cfg)
    current = sum(1 for n in notes if (have.get(n["path"]) or {}).get("hash") == n["content_hash"])
    stale = sum(1 for n in notes if n["path"] in have and have[n["path"]].get("hash") != n["content_hash"])
    conf = config(cfg)
    return {"file": kf, "notes": len(notes), "current": current, "stale": stale,
            "missing": len(notes) - current - stale, "url": conf["url"], "models": conf["models"],
            "auto": conf["auto"]}


# ── generation ───────────────────────────────────────────────────────────────

class _Lock:
    """One enrichment run at a time (a capture's auto run and a session-start run may overlap)."""

    def __enter__(self):
        os.makedirs(os.path.dirname(LOCK), exist_ok=True)
        try:
            if time.time() - os.path.getmtime(LOCK) > LOCK_STALE_S:
                os.unlink(LOCK)
        except OSError:
            pass
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            raise EnrichError("another enrichment run is in progress (~/.specitout/enrich.lock)")
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return self

    def __exit__(self, *exc):
        try:
            os.unlink(LOCK)
        except OSError:
            pass
        return False


def run(cfg: dict, paths=None, limit: int = 0, workers: int | None = None, model: str | None = None,
        auto: bool = False, progress=None) -> dict:
    """Generate keys for notes without current ones, append them to the key file, reindex those notes."""
    from .db import open_db
    from . import query as Q
    from .vectors import keys_file
    kf = keys_file(cfg)
    if not kf:
        return {"skipped": "keys are off (enrichment.file / VG_ENRICH)"}
    conf = config(cfg)
    if auto and not conf["auto"]:
        return {"skipped": "enrichment.auto is false"}
    _check_url(conf)
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        have = _records(kf)
        todo = [n for n in _eligible(db, cfg, paths) if (have.get(n["path"]) or {}).get("hash") != n["content_hash"]]
        if limit:
            todo = todo[:limit]
        if not todo:
            return {"generated": 0, "errors": 0, "file": kf, "note": "every note has current keys"}
        mdl = model or pick_model(conf, loaded_only=auto)
        notes = []
        for n in todo:
            got = Q.read_note(db, cfg, n["path"])
            if "error" in got:
                continue
            kw = n["keywords"] or ""
            try:
                kw = ", ".join(json.loads(kw)) if kw.startswith("[") else kw
            except ValueError:
                pass
            notes.append({**n, "keywords": kw, "body": MARK.sub("", got["content"]).strip()})
    finally:
        db.close()

    system, template = load_prompts()
    os.makedirs(os.path.dirname(os.path.abspath(kf)), exist_ok=True)
    lock = threading.Lock()
    done: list[str] = []
    errors: list[dict] = []
    started = time.time()

    def work(note):
        last = None
        for attempt in range(3):
            t0 = time.time()
            try:
                keys, usage = _call(conf, mdl, system, _fill(template, note))
                rec = {"path": note["path"], "hash": note["content_hash"], "model": mdl, **keys,
                       "prompt_tokens": usage.get("prompt_tokens"), "completion_tokens": usage.get("completion_tokens"),
                       "seconds": round(time.time() - t0, 2), "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
                with lock:
                    with open(kf, "a", encoding="utf-8") as fh:
                        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    done.append(note["path"])
                    if progress:
                        progress(len(done), len(notes))
                return
            except (urllib.error.URLError, ValueError, KeyError, TimeoutError, OSError) as err:
                last = err
                time.sleep(2 * (attempt + 1))
        with lock:
            errors.append({"path": note["path"], "error": str(last)[:300]})

    with _Lock():
        with cf.ThreadPoolExecutor(max_workers=max(1, workers or conf["workers"])) as ex:
            list(ex.map(work, notes))
        reindexed = 0
        if done:
            from .indexer import index_vault
            r = index_vault(cfg, full=True, paths=sorted(done), quiet=True)
            reindexed = r.get("indexed", 0)
    return {"generated": len(done), "errors": len(errors), "error_list": errors[:10], "model": mdl,
            "reindexed": reindexed, "file": kf, "minutes": round((time.time() - started) / 60, 1)}


def spawn_auto(cfg: dict, paths=()) -> bool:
    """Start a detached `sio-vault enrich --auto` for these notes (after a capture). Never blocks."""
    import subprocess
    import sys
    from .vectors import keys_file
    if not keys_file(cfg) or not config(cfg)["auto"] or os.environ.get("VG_ENRICH_AUTO", "1") in ("0", "off"):
        return False
    args = [sys.executable, "-m", "specitout.vault", "enrich", "--auto", "--quiet",
            "--db", str(cfg["db"]), "--vault", str(cfg["vault"])]
    for p in paths:
        if p:
            args += ["--path", p]
    env = dict(os.environ)
    env["PYTHONPATH"] = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + \
        (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    try:
        subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True, env=env)
        return True
    except OSError:
        return False
