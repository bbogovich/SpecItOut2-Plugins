"""Chunk vectors for the vault index (R-VAULT-043 – R-VAULT-047).

The vault client stays standard-library only (R-VAULT-027): embedding and every vector scan run in a
separate embedder process (`vg-embed` on macOS) that this module starts and talks to over JSON lines.
Without an embedder every command works as before, with full-text retrieval only, and says so.

Tables (in the index database, beside the full-text and graph tables):
  chunks(path, idx, heading, hash, vec)   one row per heading-level section; vec is float32 LE, or NULL
                                          until embedded (catch-up fills it)
  note_vectors(path, vec)                 the normalised mean of a note's chunk vectors (near-copy
                                          checks and the curator's similar pairs)
  meta: embed_model, embed_dim            a change re-embeds every chunk on the next index
  meta: vector_thresholds                 {"model", "floor", "weak", …}: the calibrated vector floor and
                                          weak-match level for this index (see thresholds())
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import re
import subprocess
from array import array

CHUNK_SCHEMA = """
  CREATE TABLE IF NOT EXISTS chunks (
    path    TEXT NOT NULL,
    idx     INTEGER NOT NULL,
    heading TEXT NOT NULL DEFAULT '',
    hash    TEXT NOT NULL,
    vec     BLOB,
    PRIMARY KEY (path, idx)
  );
  CREATE INDEX IF NOT EXISTS idx_chunks_missing ON chunks(path) WHERE vec IS NULL;
  CREATE TABLE IF NOT EXISTS note_vectors (
    path TEXT PRIMARY KEY,
    vec  BLOB NOT NULL
  );
"""

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
# R-VAULT-046, VP-5: refused at 0.97. At 0.95, 5 of 20 legitimate follow-ups (a note's first sections plus
# new material) were refused; at 0.97, 3 of 20. Every real duplicate (20 of 20) still comes back as a
# link-or-supersede suggestion (capture_eval.py, 2026-11-15). These are bge-small's levels; MODELS has each
# model's own.
DUPLICATE_AT = 0.97
LINK_OR_SUPERSEDE_AT = 0.90   # below the refusal: named as "link or supersede" rather than merely similar
SIMILAR_PAIRS = (0.90, 0.97)  # R-VAULT-047
RRF_K = 60                   # R-VAULT-045
WEAK_MATCH = 0.70     # below this best-chunk similarity a match is reported as weak (bge-small, calibrated in eval)
VECTOR_FLOOR = 0.60   # vector hits below this never seed (bge-small, calibrated in eval)
THRESHOLDS_META = "vector_thresholds"
KEYS_META = "chunk_keys"      # the enrichment file the index's key chunks came from ("" = none)
KEY_HEADING = "⁣keys"    # heading stored on enrichment key chunks; reported as "" (read from the top)

# Per-model levels. A cosine similarity means something different under each model (arctic's scores sit
# far lower than bge-small's), so every level that compares one is per model:
#   floor / weak            retrieval: vector hits below `floor` never seed; best chunk below `weak` is weak
#   floorKeys / weakKeys    the same with enrichment key chunks in the index (they raise every similarity)
#   duplicate / nearCopy /  capture: refuse / name as "link or supersede" / suggest as link candidate
#   suggest
#   pairs                   the curator's similar-unlinked band
#   queryPrefix             instruction put before a query (asymmetric models)
# bge-small: calibrated 2026-11-15 (eval/run_eval.py, capture_eval.py). arctic: retrieval levels by
# calibrate_thresholds.py (percentile match against bge-small) on the 2,595-note index, 2026-11-26 / -28;
# capture levels by rank match on note pairs (eval/calibrate_capture_levels.py: the 21 / 1,122 / 5,728 pairs
# bge-small puts at >= 0.97 / 0.90 / 0.85) on the 2,659-note index, 2026-11-29, checked with capture_eval.py
# --levels: follow-up drafts refused 3/20 (bge-small 4/20), new topics 0/16 flagged, real near-duplicates
# 20/20 named as near copies (both models).
MODELS = {
    "bge-small-en-v1.5": {
        "floor": 0.60, "weak": 0.70, "duplicate": DUPLICATE_AT, "nearCopy": LINK_OR_SUPERSEDE_AT,
        "suggest": 0.85, "pairs": SIMILAR_PAIRS, "queryPrefix": ""},
    "snowflake-arctic-embed-m-v1.5": {
        "floor": 0.245, "weak": 0.367, "floorKeys": 0.256, "weakKeys": 0.397,
        "duplicate": 0.944, "nearCopy": 0.809, "suggest": 0.714, "pairs": (0.809, 0.944),
        "queryPrefix": "Represent this sentence for searching relevant passages: "},
}
DEFAULT_MODEL = "snowflake-arctic-embed-m-v1.5"   # SIO-Vault 0.13: x2 in the 2026-11-28 efficacy analysis
FALLBACK_MODEL = "bge-small-en-v1.5"              # used while only the 0.12 model is installed


def model_profile(model: str | None) -> dict:
    """MODELS[model], or bge-small's for a model without measured levels."""
    return MODELS.get(model or "", MODELS[FALLBACK_MODEL])


def _index_model(db) -> str | None:
    from .db import get_meta
    try:
        return get_meta(db, "embed_model")
    except Exception:
        return None


def _index_has_keys(db) -> bool:
    from .db import get_meta
    try:
        return bool(get_meta(db, KEYS_META))
    except Exception:
        return False


def thresholds(db=None, cfg: dict | None = None) -> dict:
    """The vector floor and weak-match level in effect, and where each came from (`source`, per value).

    Both depend on the embedding model and on what the index chunks (enrichment key chunks raise every
    similarity), so a calibration belongs to the index, not to one global number. Order, last wins:
    the measured levels of the index's model (MODELS; the key-chunk pair when the index holds key chunks;
    bge-small's for an unmeasured model or no index); the calibration in the index meta
    (`vector_thresholds`, used only while the index holds the model it names); `embedder.vectorFloor` /
    `embedder.weakAt` in the configuration; VG_VECTOR_FLOOR / VG_WEAK_AT."""
    prof = model_profile(_index_model(db) if db is not None else None)
    keyed = db is not None and _index_has_keys(db) and "floorKeys" in prof
    out = {"floor": prof["floorKeys" if keyed else "floor"], "weak": prof["weakKeys" if keyed else "weak"]}
    source = {"floor": "default", "weak": "default"}
    stored = stored_thresholds(db) if db is not None else None
    if stored:
        out.update(floor=float(stored["floor"]), weak=float(stored["weak"]))
        source = {"floor": "index", "weak": "index"}
    e = (cfg or {}).get("embedder") or {}
    for key, conf, env in (("floor", "vectorFloor", "VG_VECTOR_FLOOR"), ("weak", "weakAt", "VG_WEAK_AT")):
        if e.get(conf) is not None:
            out[key], source[key] = float(e[conf]), "config"
        if os.environ.get(env):
            out[key], source[key] = float(os.environ[env]), "environment"
    out["source"] = source
    return out


def stored_thresholds(db) -> dict | None:
    """The index's calibration, or None when it has none, it is malformed, or it names another model."""
    from .db import get_meta
    try:
        raw = get_meta(db, THRESHOLDS_META)
        if not raw:
            return None
        t = json.loads(raw)
        if t.get("model") != get_meta(db, "embed_model"):
            return None
        float(t["floor"]), float(t["weak"])
        return t
    except Exception:   # malformed, or a store without the meta table: the defaults apply
        return None


def store_thresholds(db, model: str, floor: float, weak: float, **extra) -> dict:
    """Record a calibration for this index (runtime/eval/calibrate_thresholds.py --write)."""
    from .db import set_meta
    t = {"model": model, "floor": round(float(floor), 3), "weak": round(float(weak), 3), **extra}
    set_meta(db, THRESHOLDS_META, json.dumps(t, sort_keys=True))
    return t


# ── chunking ──────────────────────────────────────────────────────────────────

# Retrieval experiments (branch vault-retrieval-experiments): chunk prefix and enrichment keys.
#   prefix "title"   — title + keywords (the 0.12 behaviour, default)
#   prefix "lead"    — + the note's opening sentence and the parent-heading path (no LLM)
#   prefix "summary" — + the one-sentence summary from the enrichment file (LLM, proposal 1)
#   keys             — enrichment file (`sio-vault enrich`): each question, and the queries + aliases, become
#                      extra chunks (KEY_HEADING, reported as "", so a hit reads the note from the top) and
#                      extra full-text terms — doc2query/multivector. On by default from 0.13 (x2).
_CHUNK: dict = {"prefix": "title", "keys": None, "keys_path": None, "keys_mtime": None}


def keys_file(cfg: dict | None) -> str | None:
    """The enrichment-key file for this index, or None when keys are off.

    `enrichment.file` in the configuration (or VG_ENRICH); by default `<index>-keys.jsonl` beside the index
    database, so keys belong to one vault's index and a test or scratch index never picks up another's.
    "off" (or VG_ENRICH=off) disables keys."""
    c = (cfg or {}).get("enrichment") or {}
    legacy = ((cfg or {}).get("chunking") or {}).get("enrichment")
    v = os.environ.get("VG_ENRICH")
    if v is None:
        v = c.get("file") if isinstance(c, dict) else None
    if v is None:
        v = legacy
    if v is None:
        db = (cfg or {}).get("db")
        if not db or getattr(db, "startswith", None) is None or db.startswith(("postgres:", "postgresql:")):
            return None
        root, _ = os.path.splitext(os.path.expanduser(db))
        v = root + "-keys.jsonl"
    if str(v).lower() in ("", "off", "0", "false", "no", "none"):
        return None
    return os.path.expanduser(str(v))


def configure_chunking(cfg: dict | None) -> dict:
    """Chunk options: `chunking.prefix` in the configuration or VG_CHUNK_PREFIX; keys from keys_file()."""
    c = dict((cfg or {}).get("chunking") or {})
    prefix = os.environ.get("VG_CHUNK_PREFIX") or c.get("prefix") or "title"
    keys_path = keys_file(cfg)
    _CHUNK["prefix"] = prefix
    try:
        mtime = os.path.getmtime(keys_path) if keys_path else None
    except OSError:
        mtime = None
    if keys_path != _CHUNK["keys_path"] or mtime != _CHUNK["keys_mtime"]:
        _CHUNK["keys_path"], _CHUNK["keys_mtime"] = keys_path, mtime
        _CHUNK["keys"] = load_keys(keys_path) if keys_path else None
    return _CHUNK


def record_keys(db) -> None:
    """Note in the index meta whether its chunks carry enrichment keys (thresholds() picks the level pair)."""
    from .db import set_meta
    k = _CHUNK.get("keys")
    set_meta(db, KEYS_META, _CHUNK["keys_path"] if k else "")
    set_meta(db, EMBED_RULE_META, EMBED_RULE)


def load_keys(path: str) -> dict:
    keys: dict = {}
    p = os.path.expanduser(path)
    if not os.path.isfile(p):
        return keys
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
                keys[r["path"]] = r            # the last record for a path wins (reruns append)
            except (ValueError, KeyError):
                pass
    return keys


def note_keys(path: str | None) -> dict | None:
    k = _CHUNK.get("keys")
    return k.get(path) if (k and path) else None


_MD = re.compile(r"[*_`>#\[\]]+")
_LABEL = re.compile(r"\A(?:\*\*)?(?:symptom|decision|definition|task|root cause|summary|context|why|fix)(?::\*\*|\*\*:|:)\s*", re.I)


def lead_sentence(title: str, body: str, limit: int = 240) -> str:
    """The note's opening sentence (first prose line, markdown stripped), unless it only restates the title."""
    in_fence = False
    for line in body.splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        t = line.strip()
        if in_fence or not t or HEADING.match(t) or t.startswith(("|", "- [", "![", "---", "←", "[[")) \
                or re.fullmatch(r"(#[\w/-]+\s*)+", t):
            continue
        t = _MD.sub("", _LABEL.sub("", t)).strip()
        if len(t) < 25:
            continue
        m = re.match(r"(.{25,}?[.!?])(\s|$)", t)
        t = (m.group(1) if m else t)[:limit]
        tl, ti = t.lower().rstrip(". "), title.strip().lower().rstrip(". ")
        if tl == ti or ti.startswith(tl) or (tl.startswith(ti) and len(tl) - len(ti) < 15):
            continue
        return t
    return ""


def chunk_note(title: str, keywords: list, body: str, path: str | None = None) -> list[dict]:
    """Heading-level chunks, each prefixed with the note's title and keywords (R-VAULT-043).
    Fenced code is kept with its section; a note always yields at least one chunk."""
    mode = _CHUNK.get("prefix") or "title"
    keys = note_keys(path)
    prefix = title.strip()
    if keywords:
        prefix += "\n" + ", ".join(keywords)
    if mode == "lead":
        lead = lead_sentence(title, body)
        if lead:
            prefix += "\n" + lead
    elif mode == "summary" and keys and keys.get("summary"):
        prefix += "\n" + keys["summary"]
    sections: list[tuple[str, list[str], str]] = [("", [], "")]
    in_fence = False
    stack: list[tuple[int, str]] = []
    for line in body.splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
        m = None if in_fence else HEADING.match(line)
        if m:
            level, name = len(m.group(1)), m.group(2).strip()
            stack = [(l, n) for l, n in stack if l < level]
            trail = " > ".join(n for _, n in stack if n.lower() != title.strip().lower())
            stack.append((level, name))
            sections.append((name, [], trail))
        else:
            sections[-1][1].append(line)
    out = []
    for heading, lines, trail in sections:
        text = "\n".join(lines).strip()
        if not text and heading.lower() in ("", title.strip().lower()):
            continue
        if heading.lower() == "related" and all(l.strip().startswith(("-", "*")) or not l.strip() for l in lines):
            continue   # the generated link list is graph data, not content
        head = heading if heading and heading.lower() != title.strip().lower() else ""
        if head and trail and mode in ("lead", "summary"):
            head = trail + " > " + head
        parts = [prefix] + ([head] if head else []) + ([text] if text else [])
        out.append({"heading": heading, "text": "\n".join(parts), "_head": head, "_section": text})
    if not out:
        out.append({"heading": "", "text": prefix})
    if keys:
        base = title.strip()
        for q in keys.get("questions") or []:
            out.append({"heading": KEY_HEADING, "text": base + "\n" + q, "key": True})
        extra = list(keys.get("queries") or []) + list(keys.get("aliases") or [])
        if extra:
            out.append({"heading": KEY_HEADING, "text": base + "\n" + "; ".join(extra), "key": True})
    summary = None
    for c in out:
        if c.get("key"):
            c["embed"] = embed_text(c["text"])
            continue
        section = c.pop("_section", "")
        if formula_dense(section):
            if summary is None:
                summary = ((keys or {}).get("summary") or "").strip() or _note_summary(body)
            pre = [prefix] + ([c["_head"]] if c.get("_head") else []) + ([summary] if summary and summary not in prefix else [])
            c["embed"] = embed_text("\n".join(pre + ([section] if section else [])))
            c["dense"] = True
        else:
            c["embed"] = embed_text(c["text"])
        c.pop("_head", None)
    for i, c in enumerate(out):
        c["idx"] = i
        # R-VAULT-013.C14: the hash is of the text the embedder is given, so a change to that text (the
        # note's, or the rule's) invalidates the vector and the next pass re-embeds the chunk.
        c["hash"] = hashlib.sha1(c["embed"].encode("utf-8", errors="surrogatepass")).hexdigest()[:16]
    return out


# R-VAULT-013.C12-C14 (#37, VP-31, VP-34): what the embedder is given. Figures and symbols (`0.397`, `±15`,
# `@3`, `→`) carry little meaning for the model and drew unrelated neighbours; they are left out of the embedded
# text (the note, its full-text row and the stored chunk rows are unchanged). A section made mostly of them
# (more than FORMULA_DENSE of its tokens) is embedded behind its heading and the note's summary instead.
EMBED_RULE = "strip-symbols-1"     # bump when embed_text / formula_dense change: the next whole-vault pass re-chunks
EMBED_RULE_META = "embed_text_rule"
FORMULA_DENSE = 0.40
_WRAP = "*_`'\"()[]{},;:!?“”‘’"
_UNITS = frozenset("""ms s sec secs min mins h hr hrs d k m x b kb mb gb tb kib mib gib px pt em rem fps hz khz mhz ghz
tok toks µs us ns""".split())
_UNIT_TOKEN = re.compile(r"[^\w]*\d[\d.,]*([a-zµ%]+)\W*", re.I)
_STRUCTURAL = re.compile(r"[-*+|#>:_]+|={3,}|\d+[.)]")
_OPERATOR = re.compile(r"[=^±×÷→←↔⇒⇐≤≥≈≠∑√∞@]")


def _symbolic(token: str) -> bool:
    """A token made only of digits, units, operators and symbols (no word in it)."""
    core = token.strip(_WRAP)
    if not any(ch.isalpha() for ch in core):
        return True
    m = _UNIT_TOKEN.fullmatch(core)
    return bool(m) and m.group(1).lower() in _UNITS


def embed_text(text: str) -> str:
    """The chunk text as the embedder gets it: symbolic tokens left out, lines that held only them dropped."""
    lines = []
    for line in text.splitlines():
        kept = [t for t in line.split() if not _symbolic(t)]
        if kept:
            lines.append(" ".join(kept))
    return "\n".join(lines)


def formula_dense(text: str) -> bool:
    """More than FORMULA_DENSE of the section's tokens are formula or symbol tokens (markdown structure —
    bullets, table pipes, rules, list numbers — counts as neither)."""
    toks = [t for t in text.split() if not _STRUCTURAL.fullmatch(t)]
    if not toks:
        return False
    formula = sum(1 for t in toks if _symbolic(t) or _OPERATOR.search(t))
    return formula / len(toks) > FORMULA_DENSE


def _note_summary(body: str) -> str:
    from .indexer import _first_meaningful_line   # the index's `summary` column
    return _first_meaningful_line(body)


def keys_fts_text(path: str | None) -> str:
    """Enrichment keys as full-text terms, appended to the note's body column."""
    k = note_keys(path)
    if not k:
        return ""
    return "\n".join([*(k.get("questions") or []), *(k.get("queries") or []), *(k.get("aliases") or [])])


def query_prefix(cfg: dict | None, model: str | None = None) -> str:
    """Instruction prefixed to the query before embedding (asymmetric models such as arctic-embed):
    VG_QUERY_PREFIX, else `embedder.queryPrefix`, else the model's own (MODELS)."""
    v = os.environ.get("VG_QUERY_PREFIX")
    if v is None:
        v = ((cfg or {}).get("embedder") or {}).get("queryPrefix")
    if v is None:
        v = model_profile(model).get("queryPrefix") or ""
    return v


# ── vector maths (small, pure Python: means and one-off comparisons only) ────

def unpack(blob: bytes) -> array:
    a = array("f")
    a.frombytes(blob)
    return a


def pack(vec) -> bytes:
    return array("f", vec).tobytes()


def mean_unit(vectors: list) -> bytes | None:
    if not vectors:
        return None
    dim = len(vectors[0])
    acc = [0.0] * dim
    for v in vectors:
        for i in range(dim):
            acc[i] += v[i]
    n = math.sqrt(sum(x * x for x in acc)) or 1.0
    return pack([x / n for x in acc])


# ── the embedder process ─────────────────────────────────────────────────────

class EmbedderUnavailable(Exception):
    pass


RERANK_MODEL = "ms-marco-MiniLM-L6-v2"


def reranker_config(cfg: dict) -> dict:
    """`reranker` in the configuration: {"command": …, "model": …, "enabled": …}. A cross-encoder run by
    the same vg-embed binary. Off unless enabled there or VG_RERANK=1 (the RAG-review experiment)."""
    r = dict(cfg.get("reranker") or {})
    home = os.path.expanduser("~/.specitout")
    r.setdefault("command", os.path.join(home, "bin", "vg-embed"))
    r.setdefault("model", os.path.join(home, "models", RERANK_MODEL))
    env = os.environ.get("VG_RERANK", "").lower()
    if env in ("off", "0", "false", "no"):
        r["enabled"] = False
    elif env in ("1", "on", "true", "yes"):
        r["enabled"] = True
    r.setdefault("enabled", False)
    return r


def embedder_config(cfg: dict) -> dict:
    """`embedder` in the configuration: {"command": …, "model": …, "enabled": true}. Defaults to the
    SIO-Vault install locations under ~/.specitout. VG_EMBEDDER=off disables it (evaluation, tests)."""
    e = dict(cfg.get("embedder") or {})
    home = os.path.expanduser("~/.specitout")
    e.setdefault("command", os.path.join(home, "bin", "vg-embed"))
    if "model" not in e:
        # arctic once installed (scripts/setup_embedder.sh); until then the 0.12 model keeps working
        models = os.path.join(home, "models")
        pick = DEFAULT_MODEL
        if not _model_installed(os.path.join(models, DEFAULT_MODEL)) and \
                _model_installed(os.path.join(models, FALLBACK_MODEL)):
            pick = FALLBACK_MODEL
        e["model"] = os.path.join(models, pick)
    if os.environ.get("VG_EMBED_MODEL"):          # retrieval experiments: another model directory
        e["model"] = os.path.expanduser(os.environ["VG_EMBED_MODEL"])
    if os.environ.get("VG_EMBEDDER", "").lower() in ("off", "0", "false", "no"):
        e["enabled"] = False
    e.setdefault("enabled", True)
    return e


def _model_installed(d: str) -> bool:
    return os.path.isfile(os.path.join(d, "model.safetensors")) or os.path.isfile(os.path.join(d, "model.onnx"))


class _held_open:
    """Keep one connection to a SQLite index open while the embedder reads it.

    The embedder opens the index read-only. A WAL-mode database whose last connection has closed
    has no -shm file, and a read-only connection may not create one, so the open fails with "unable
    to open database file" (measured 2026-11-18: every capture's near-copy check was skipped whenever
    no other process held the index). An open connection here keeps the -shm file in place."""

    def __init__(self, db_path):
        self.path, self.conn = db_path, None

    def __enter__(self):
        import sqlite3
        if self.path and os.path.isfile(self.path):
            try:
                self.conn = sqlite3.connect(self.path, timeout=5)
                self.conn.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchall()
            except Exception:
                self.conn = None
        return self

    def __exit__(self, *exc):
        if self.conn is not None:
            self.conn.close()
        return False


class Embedder:
    """One long-lived embedder process per `vg` invocation, started on first use."""

    def __init__(self, cfg: dict, conf: dict | None = None):
        self.conf = conf or embedder_config(cfg)
        self.proc = None
        self.reason = None
        self.model = os.path.basename(self.conf["model"].rstrip("/"))
        self.dim = None
        if not self.conf["enabled"]:
            self.reason = "disabled (embedder.enabled is false or VG_EMBEDDER=off)"
        elif not (os.path.isfile(self.conf["command"]) and os.access(self.conf["command"], os.X_OK)):
            self.reason = (f"no embedder at {self.conf['command']} — install it with the SIO-Vault "
                           "`scripts/setup_embedder.sh`")
        elif not os.path.isfile(os.path.join(self.conf["model"], "model.safetensors")) and \
                not os.path.isfile(os.path.join(self.conf["model"], "model.onnx")):
            self.reason = f"no model at {self.conf['model']} — run the SIO-Vault `scripts/setup_embedder.sh`"

    @property
    def available(self) -> bool:
        return self.reason is None

    def _call(self, req: dict) -> dict:
        if not self.available:
            raise EmbedderUnavailable(self.reason)
        if self.proc is None or self.proc.poll() is not None:
            try:
                self.proc = subprocess.Popen([self.conf["command"], "--model", self.conf["model"]],
                                             stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                             stderr=subprocess.PIPE, text=True, bufsize=1)
            except OSError as err:
                self.reason = f"embedder failed to start: {err}"
                raise EmbedderUnavailable(self.reason)
        try:
            self.proc.stdin.write(json.dumps(req) + "\n")
            self.proc.stdin.flush()
            line = self.proc.stdout.readline()
        except (BrokenPipeError, OSError) as err:
            self.reason = f"embedder stopped: {err}"
            raise EmbedderUnavailable(self.reason)
        if not line:
            err = (self.proc.stderr.read() or "").strip()[-300:]
            self.reason = f"embedder exited: {err or 'no output'}"
            raise EmbedderUnavailable(self.reason)
        resp = json.loads(line)
        if "error" in resp:
            raise EmbedderUnavailable(f"embedder error: {resp['error']}")
        if resp.get("dim"):
            self.dim = resp["dim"]
        return resp

    def embed(self, texts: list[str], batch: int = 64) -> list[bytes]:
        out: list[bytes] = []
        for i in range(0, len(texts), batch):
            resp = self._call({"texts": texts[i:i + batch]})
            out += [base64.b64decode(v) for v in resp["vectors"]]
        return out

    def search(self, db_path: str, *, query: str | None = None, vector: bytes | None = None,
               table: str = "chunks", k: int = 300, paths=None, exclude=None) -> dict:
        req = {"op": "search", "db": db_path, "table": table, "k": k}
        if query is not None:
            req["query"] = query
        else:
            req["vector"] = base64.b64encode(vector).decode()
        if paths is not None:
            req["paths"] = sorted(paths)
        if exclude:
            req["exclude"] = list(exclude)
        with _held_open(db_path):
            return self._call(req)

    def pairs(self, db_path: str, lo: float, hi: float) -> list[dict]:
        with _held_open(db_path):
            return self._call({"op": "pairs", "db": db_path, "min": lo, "max": hi})["pairs"]

    def rerank(self, query: str, docs: list[str]) -> list[float]:
        return self._call({"op": "rerank", "query": query, "docs": docs})["scores"]

    def close(self):
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.stdin.close()
                self.proc.wait(timeout=5)
            except Exception:
                self.proc.kill()


# ── index integration ────────────────────────────────────────────────────────

def ensure_schema(db) -> None:
    if getattr(db, "kind", "sqlite") == "postgres":
        return   # created with the store (pgstore.SCHEMA)
    db.conn.executescript(CHUNK_SCHEMA)


def _pg(db) -> bool:
    return getattr(db, "kind", "sqlite") == "postgres"


def _vsql(db) -> str:
    return "?::vector" if _pg(db) else "?"


def _vval(db, blob):
    if blob is None or not _pg(db):
        return blob
    from .pgstore import vec_param
    return vec_param(blob)


def has_chunks(db, path: str) -> bool:
    return db.get("SELECT 1 FROM chunks WHERE path = ? LIMIT 1", path) is not None


def write_chunks(db, path: str, chunks: list[dict], embedder: Embedder | None) -> dict:
    """Replace a note's chunk rows. A chunk whose hash is unchanged keeps its vector; changed ones are
    embedded now when an embedder is available, else stored without a vector for catch-up."""
    old = {r["hash"]: r["vec"] for r in db.all("SELECT hash, vec FROM chunks WHERE path = ?", path)}
    need = [c for c in chunks if old.get(c["hash"]) is None]
    vecs: dict = {}
    if need and embedder is not None and embedder.available:
        try:
            for c, v in zip(need, embedder.embed([c["embed"] for c in need])):
                vecs[c["hash"]] = v
        except EmbedderUnavailable:
            pass
    db.run("DELETE FROM chunks WHERE path = ?", path)
    for c in chunks:
        v = old.get(c["hash"]) or vecs.get(c["hash"])
        db.run(f"INSERT INTO chunks (path, idx, heading, hash, vec) VALUES (?, ?, ?, ?, {_vsql(db)})",
               path, c["idx"], c["heading"], c["hash"], _vval(db, v))
    _note_vector(db, path)
    return {"chunks": len(chunks), "embedded": len(vecs), "pending": len(need) - len(vecs)}


def _note_vector(db, path: str) -> None:
    """The note's mean vector, over its content chunks only: enrichment key chunks are left out so a
    draft (which has no keys yet) compares with notes like for like in the near-copy check."""
    rows = db.all("SELECT vec FROM chunks WHERE path = ? AND heading != ? ORDER BY idx", path, KEY_HEADING)
    if not rows or any(r["vec"] is None for r in rows):
        db.run("DELETE FROM note_vectors WHERE path = ?", path)
        return
    db.run(f"INSERT INTO note_vectors (path, vec) VALUES (?, {_vsql(db)}) ON CONFLICT(path) DO UPDATE SET vec = excluded.vec",
           path, _vval(db, mean_unit([unpack(r["vec"]) for r in rows])))


def remove(db, path: str) -> None:
    db.run("DELETE FROM chunks WHERE path = ?", path)
    db.run("DELETE FROM note_vectors WHERE path = ?", path)


def check_model(db, embedder: Embedder) -> bool:
    """R-VAULT-043: a different model or dimension than the index holds clears every vector, so the
    catch-up pass re-embeds them all. Returns True when vectors were cleared."""
    from .db import get_meta, set_meta
    if not embedder.available:
        return False
    try:
        info = embedder._call({"texts": [""]})
    except EmbedderUnavailable:
        return False
    model, dim = embedder.model, str(info.get("dim"))
    if get_meta(db, "embed_model") == model and get_meta(db, "embed_dim") == dim:
        return False
    cleared = db.get("SELECT COUNT(*) AS c FROM chunks WHERE vec IS NOT NULL")["c"]
    db.run("UPDATE chunks SET vec = NULL")
    db.run("DELETE FROM note_vectors")
    if _pg(db) and dim.isdigit():
        from .pgstore import set_vector_dim
        set_vector_dim(db, int(dim))
    set_meta(db, "embed_model", model)
    set_meta(db, "embed_dim", dim)
    return cleared > 0


def backfill(db, embedder: Embedder, batch: int = 256, progress=None) -> dict:
    """Catch-up: embed every chunk stored without a vector (notes indexed while no embedder was
    installed, written on another machine, or cleared by a model change)."""
    done, failed = 0, None
    if not embedder.available:
        return {"embedded": 0, "pending": _pending(db), "reason": embedder.reason}
    while True:
        rows = db.all("SELECT c.path, c.idx, n.title, n.keywords FROM chunks c JOIN nodes n ON n.path = c.path "
                      "WHERE c.vec IS NULL ORDER BY c.path, c.idx LIMIT ?", batch)
        if not rows:
            break
        # Rebuild the chunk text from the note (chunks store hashes, not text).
        texts, keys = [], []
        by_path: dict = {}
        for r in rows:
            by_path.setdefault(r["path"], []).append(r["idx"])
        for path in by_path:
            chunks = _rechunk(db, path)
            for c in chunks:
                if c["idx"] in by_path[path]:
                    texts.append(c["embed"])
                    keys.append((path, c["idx"], c["hash"]))
        if not texts:
            break
        try:
            vecs = embedder.embed(texts)
        except EmbedderUnavailable as err:
            failed = str(err)
            break
        with db.transaction():
            for (path, idx, h), v in zip(keys, vecs):
                db.run(f"UPDATE chunks SET vec = {_vsql(db)} WHERE path = ? AND idx = ? AND hash = ?",
                       _vval(db, v), path, idx, h)
            for path in by_path:
                _note_vector(db, path)
        done += len(vecs)
        if progress:
            progress(done)
        if len(keys) < len(rows):   # some rows no longer match their note: re-chunk those notes
            for path in by_path:
                stale = db.get("SELECT 1 FROM chunks WHERE path = ? AND vec IS NULL", path)
                if stale:
                    with db.transaction():
                        write_chunks(db, path, _rechunk(db, path), embedder)
    out = {"embedded": done, "pending": _pending(db)}
    if failed:
        out["reason"] = failed
    return out


_VAULT_ROOT: dict = {}


def _rechunk(db, path: str) -> list[dict]:
    from .frontmatter import parse_note
    root = _VAULT_ROOT.get("root")
    row = db.get("SELECT title, keywords FROM nodes WHERE path = ?", path)
    if not root or not row:
        return []
    try:
        with open(os.path.join(root, path), "rb") as fh:
            raw = fh.read().decode("utf-8", errors="replace")
    except OSError:
        return []
    kws = json.loads(row["keywords"] or "[]")
    return chunk_note(row["title"], kws, parse_note(raw)["body"], path)


def _pending(db) -> int:
    return db.get("SELECT COUNT(*) AS c FROM chunks WHERE vec IS NULL")["c"]


def status(db, embedder: Embedder, cfg: dict | None = None) -> dict:
    from .db import get_meta
    total = db.get("SELECT COUNT(*) AS c FROM chunks")["c"]
    pending = _pending(db)
    notes = db.get("SELECT COUNT(*) AS c FROM nodes")["c"]
    chunked = db.get("SELECT COUNT(DISTINCT path) AS c FROM chunks")["c"]
    return {
        "embedder": "available" if embedder.available else "unavailable",
        "reason": embedder.reason,
        "command": embedder.conf["command"], "model_dir": embedder.conf["model"],
        "index_model": get_meta(db, "embed_model"), "index_dim": get_meta(db, "embed_dim"),
        "thresholds": thresholds(db, cfg),
        "keys": {"file": get_meta(db, KEYS_META) or None,
                 "key_chunks": db.get("SELECT COUNT(*) AS c FROM chunks WHERE heading = ?", KEY_HEADING)["c"]},
        **({"upgrade": f"{embedder.model} is the 0.12 model; install {DEFAULT_MODEL} with the SIO-Vault "
                       "`scripts/setup_embedder.sh`, then `sio-vault vectors build`"}
           if embedder.model == FALLBACK_MODEL and DEFAULT_MODEL != FALLBACK_MODEL
           and "model" not in ((cfg or {}).get("embedder") or {}) else {}),
        "notes": notes, "notes_chunked": chunked, "notes_with_vector":
            db.get("SELECT COUNT(*) AS c FROM note_vectors")["c"],
        "chunks": total, "chunks_embedded": total - pending, "chunks_pending": pending,
        "vector_bytes": (db.get("SELECT COUNT(vec) AS c FROM chunks")["c"] * int(get_meta(db, "embed_dim") or 384) * 4 if _pg(db)
                         else db.get("SELECT COALESCE(SUM(LENGTH(vec)),0) AS b FROM chunks")["b"]),
        "store": getattr(db, "kind", "sqlite"),
    }


# ── write-time checks (R-VAULT-046) ──────────────────────────────────────────

SUGGEST_AT = 0.85   # existing notes this close are returned as link candidates (measured)


def reranker(cfg: dict) -> "Embedder | None":
    """The cross-encoder process (an Embedder on the reranker model), or None when off or not installed."""
    conf = reranker_config(cfg)
    if not conf["enabled"]:
        return None
    r = Embedder(cfg, conf)
    return r if r.available else None


def similar_to_draft(cfg: dict, contents: str, exclude=(), k: int = 5, embedder: Embedder | None = None):
    """Nearest existing notes to a note about to be written: (hits, reason). hits is None when
    vectors are unavailable; the write then proceeds unchecked and says so."""
    from .frontmatter import parse_note
    emb = embedder or Embedder(cfg)
    try:
        if not emb.available:
            return None, emb.reason
        parsed = parse_note(contents)
        fm = parsed["frontmatter"]
        kws = fm.get("keywords") if isinstance(fm.get("keywords"), list) else []
        chunks = chunk_note(str(fm.get("title") or ""), kws, parsed["body"])
        vec = mean_unit([unpack(v) for v in emb.embed([c["embed"] for c in chunks])])
        from .db import store_kind, open_db
        if store_kind() == "postgres":
            from .pgstore import note_hits
            db = open_db(cfg["db"], readonly=True, create=False)
            try:
                hits = note_hits(db, vec, k=k, exclude=list(exclude))
            finally:
                db.close()
        else:
            hits = emb.search(cfg["db"], vector=vec, table="notes", k=k, exclude=list(exclude))["hits"]
        return [{"path": h["path"], "similarity": round(h["score"], 4)} for h in hits], None
    except EmbedderUnavailable as err:
        return None, str(err)
    except Exception as err:   # a missing table (index never built) must not block a write
        return None, f"similarity check skipped: {err}"
    finally:
        if embedder is None:
            emb.close()


def _configured_model(cfg: dict) -> str:
    return os.path.basename(embedder_config(cfg)["model"].rstrip("/"))


def write_check(cfg: dict, contents: str, exclude=(), allow_similar: bool = False) -> dict:
    """{"refuse": msg} for a near-copy, else {"similar": [...]} / {"similarity": "unavailable: …"}."""
    hits, reason = similar_to_draft(cfg, contents, exclude)
    if hits is None:
        return {"similarity": f"unchecked: {reason}"}
    prof = model_profile(_configured_model(cfg))
    near = [h for h in hits if h["similarity"] >= prof["duplicate"]]
    if near and not allow_similar:
        h = near[0]
        return {"refuse": (f"Near-copy of an existing note: {h['path']} (similarity {h['similarity']:.3f} ≥ "
                           f"{prof['duplicate']}). Nothing was written. Update or link that note instead, or pass "
                           "--allow-similar if this is a deliberate sibling."), "similar": near}
    out = {"similar": [h for h in hits if h["similarity"] >= prof["suggest"]][:3]}
    close = [h for h in hits if h["similarity"] >= prof["nearCopy"]]
    if close:
        out["nearCopy"] = (f"{close[0]['path']} is very close (similarity {close[0]['similarity']:.3f}): if this note "
                           "restates it, supersede it (`--supersedes`) or update it instead; if it extends it, "
                           "link the two (`--link <path>:extends:0.85`).")
    return out


def similar_unlinked(cfg: dict, limit: int = 30) -> dict:
    """R-VAULT-047: note pairs with similarity 0.90–0.95 and no link either way, for the curator to
    merge, link or supersede. Read-only; never changes anything."""
    from .db import open_db
    emb = Embedder(cfg)
    band = tuple(model_profile(emb.model)["pairs"])
    try:
        from .db import store_kind
        if store_kind() == "postgres":
            from .db import open_db as _open
            from .pgstore import note_pairs
            _db = _open(cfg["db"], readonly=True, create=False)
            try:
                pairs = note_pairs(_db, *band)
            finally:
                _db.close()
        elif not emb.available:
            return {"available": False, "reason": emb.reason}
        else:
            pairs = emb.pairs(cfg["db"], *band)
    except EmbedderUnavailable as err:
        return {"available": False, "reason": str(err)}
    finally:
        emb.close()
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        linked = {(r["src_path"], r["dst_path"]) for r in db.all("SELECT src_path, dst_path FROM edges")}
        # VP-24: daily logs share one template, so their pairs (0.96–0.97) swamped the list; they are never
        # merged or linked to each other. Excluded folders are left out as everywhere else.
        daily = (cfg.get("dailyDir") or "DailyNotes").strip("/") + "/"
        dailies = {r["path"] for r in db.all("SELECT path FROM nodes WHERE type = 'daily'")}
        excluded = tuple((cfg.get("exclude") or {}).get("folders") or ()) + (daily,)
        out = [p for p in pairs if (p["a"], p["b"]) not in linked and (p["b"], p["a"]) not in linked
               and not (p["a"].startswith(excluded) or p["b"].startswith(excluded))
               and p["a"] not in dailies and p["b"] not in dailies]
    finally:
        db.close()
    return {"available": True, "range": list(band), "count": len(out),
            "pairs": [{**p, "score": round(p["score"], 4)} for p in out[:limit]]}
