"""The PostgreSQL + pgvector store for the vault index, behind the same `Db` interface as SQLite.

Statements are written once, in the SQLite dialect the client always used, and translated here:
`?` and `:name` placeholders, INSERT OR IGNORE / REPLACE, GROUP_CONCAT, datetime('now') and the
"no limit" LIMIT -1. Full-text search and vector search are the two operations that differ in kind,
so they have their own functions (fts_rows, vector_hits, note_hits, note_pairs).
"""
from __future__ import annotations

import os
import re
from contextlib import contextmanager

from .pgwire import PgConnection, PgError

SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS nodes (
  path TEXT PRIMARY KEY, title TEXT NOT NULL, type TEXT NOT NULL DEFAULT '', area TEXT NOT NULL DEFAULT '',
  project TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'active',
  confidence TEXT NOT NULL DEFAULT 'derived', source TEXT NOT NULL DEFAULT '',
  tags TEXT NOT NULL DEFAULT '[]', keywords TEXT NOT NULL DEFAULT '[]', summary TEXT NOT NULL DEFAULT '',
  word_count INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL,
  content_hash TEXT NOT NULL DEFAULT '',
  indexed_at TEXT NOT NULL DEFAULT to_char(timezone('UTC', now()), 'YYYY-MM-DD HH24:MI:SS'));
CREATE INDEX IF NOT EXISTS idx_nodes_area ON nodes(area);
CREATE INDEX IF NOT EXISTS idx_nodes_type ON nodes(type);
CREATE INDEX IF NOT EXISTS idx_nodes_project ON nodes(project);
CREATE INDEX IF NOT EXISTS idx_nodes_status ON nodes(status);
CREATE TABLE IF NOT EXISTS edges (
  src_path TEXT NOT NULL REFERENCES nodes(path) ON DELETE CASCADE, dst_path TEXT NOT NULL,
  rel TEXT NOT NULL DEFAULT 'relates-to', weight DOUBLE PRECISION NOT NULL DEFAULT 0.25,
  link_text TEXT NOT NULL DEFAULT '', is_embed INTEGER NOT NULL DEFAULT 0, annotated INTEGER NOT NULL DEFAULT 0,
  note TEXT NOT NULL DEFAULT '', PRIMARY KEY (src_path, dst_path, rel));
CREATE INDEX IF NOT EXISTS idx_edges_src ON edges(src_path);
CREATE INDEX IF NOT EXISTS idx_edges_dst ON edges(dst_path);
CREATE INDEX IF NOT EXISTS idx_edges_rel ON edges(rel);
CREATE TABLE IF NOT EXISTS tags (path TEXT NOT NULL REFERENCES nodes(path) ON DELETE CASCADE, tag TEXT NOT NULL,
  PRIMARY KEY (path, tag));
CREATE INDEX IF NOT EXISTS idx_tags_tag ON tags(tag);
CREATE TABLE IF NOT EXISTS keywords (path TEXT NOT NULL REFERENCES nodes(path) ON DELETE CASCADE,
  keyword TEXT NOT NULL, PRIMARY KEY (path, keyword));
CREATE INDEX IF NOT EXISTS idx_keywords_keyword ON keywords(keyword);
DO $$ BEGIN
  -- Only when missing: ALTER TABLE takes an exclusive lock even with IF NOT EXISTS, and this runs per connection.
  IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'nodes' AND column_name = 'projects') THEN
    ALTER TABLE nodes ADD COLUMN projects TEXT NOT NULL DEFAULT '[]';
  END IF;
END $$;
CREATE TABLE IF NOT EXISTS projects (path TEXT NOT NULL REFERENCES nodes(path) ON DELETE CASCADE,
  project TEXT NOT NULL, PRIMARY KEY (path, project));
CREATE INDEX IF NOT EXISTS idx_projects_project ON projects(project);
DO $$ BEGIN
  -- VP-1: literal tokens (paths, URLs, identifiers) are found through a trigram index on the note text;
  -- the tsvector parser splits them into parts. Created once; skipped without a lock afterwards.
  IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_node_fts_text_trgm') THEN
    CREATE EXTENSION IF NOT EXISTS pg_trgm;
    CREATE INDEX idx_node_fts_text_trgm ON node_fts USING gin ((title || ' ' || headings || ' ' || body) gin_trgm_ops);
  END IF;
END $$;
CREATE TABLE IF NOT EXISTS node_fts (
  path TEXT PRIMARY KEY, title TEXT NOT NULL DEFAULT '', tags TEXT NOT NULL DEFAULT '',
  headings TEXT NOT NULL DEFAULT '', body TEXT NOT NULL DEFAULT '',
  tsv tsvector GENERATED ALWAYS AS (
    setweight(to_tsvector('simple', title), 'A') || setweight(to_tsvector('simple', tags), 'B') ||
    setweight(to_tsvector('simple', headings), 'C') || setweight(to_tsvector('simple', left(body, 900000)), 'D')
  ) STORED);
CREATE INDEX IF NOT EXISTS idx_node_fts_tsv ON node_fts USING gin(tsv);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS issues (path TEXT NOT NULL, kind TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (path, kind, detail));
CREATE TABLE IF NOT EXISTS chunks (path TEXT NOT NULL, idx INTEGER NOT NULL, heading TEXT NOT NULL DEFAULT '',
  hash TEXT NOT NULL, vec vector(384), PRIMARY KEY (path, idx));
CREATE INDEX IF NOT EXISTS idx_chunks_missing ON chunks(path) WHERE vec IS NULL;
CREATE INDEX IF NOT EXISTS idx_chunks_hnsw ON chunks USING hnsw (vec vector_cosine_ops);
CREATE TABLE IF NOT EXISTS note_vectors (path TEXT PRIMARY KEY, vec vector(384) NOT NULL);
CREATE INDEX IF NOT EXISTS idx_note_vectors_hnsw ON note_vectors USING hnsw (vec vector_cosine_ops);
"""

FTS_CONFIG = "simple"   # no stemming or stopwords: literal tokens (errors, flags, identifiers) match as written
UPSERT_EDGES = (" ON CONFLICT (src_path, dst_path, rel) DO UPDATE SET weight = excluded.weight, "
                "link_text = excluded.link_text, is_embed = excluded.is_embed, annotated = excluded.annotated, "
                "note = excluded.note")
_CACHE: dict = {}


def translate(sql: str) -> str:
    """SQLite-dialect statement → PostgreSQL, with `?` numbered as $1, $2, …"""
    hit = _CACHE.get(sql)
    if hit:
        return hit
    s = sql
    if re.search(r"\bINSERT\s+OR\s+IGNORE\s+INTO\b", s, re.I):
        s = re.sub(r"\bINSERT\s+OR\s+IGNORE\s+INTO\b", "INSERT INTO", s, flags=re.I).rstrip().rstrip(";") + " ON CONFLICT DO NOTHING"
    if re.search(r"\bINSERT\s+OR\s+REPLACE\s+INTO\s+edges\b", s, re.I):
        s = re.sub(r"\bINSERT\s+OR\s+REPLACE\s+INTO\b", "INSERT INTO", s, flags=re.I).rstrip().rstrip(";") + UPSERT_EDGES
    s = re.sub(r"datetime\('now'\)", "to_char(timezone('UTC', now()), 'YYYY-MM-DD HH24:MI:SS')", s, flags=re.I)
    s = re.sub(r"GROUP_CONCAT\(([^)]*)\)", r"string_agg(\1, ',')", s, flags=re.I)
    s = re.sub(r"\bLIMIT\s+\?", "LIMIT NULLIF(GREATEST(?::bigint, -1), -1)", s, flags=re.I)  # SQLite: negative = none
    out, n, quote = [], 0, False
    for ch in s:
        if ch == "'":
            quote = not quote
        if ch == "?" and not quote:
            n += 1
            out.append(f"${n}")
        else:
            out.append(ch)
    s = "".join(out)
    _CACHE[sql] = s
    return s


class PgDb:
    """The `Db` interface (all / get / run / run_named / exec / transaction / close) on PostgreSQL."""
    kind = "postgres"

    def __init__(self, store: dict):
        self.store = store
        pw = store.get("password") or ""
        pf = store.get("passwordFile")
        if not pw and pf:
            with open(os.path.expanduser(pf)) as fh:
                pw = fh.read().strip()
        if not pw:
            pw = os.environ.get("VG_PG_PASSWORD", "")
        host, port = store.get("host", "127.0.0.1"), int(store.get("port", 5433))
        try:
            self.pg = PgConnection(host=host, port=port, user=store.get("user", "vault"), password=pw,
                                   database=store.get("database", "vault"))
        except (OSError, ConnectionError) as err:
            where = os.path.dirname(os.path.dirname(os.path.expanduser(pf))) if pf else "the instance folder"
            raise RuntimeError(f"Vault store unavailable: PostgreSQL at {host}:{port} did not answer ({err}). "
                               f"Start it with `docker compose up -d` in {where}, or set store.kind to "
                               "\"sqlite\" in ~/.claude/specitout.json.") from err
        self.conn = self   # callers that reach for db.conn.executescript get exec()
        self.pg.query("SET client_min_messages = warning")
        if not _CACHE.get("__schema__") or self.pg.vector_oid is None:
            self.pg.query(SCHEMA)
            _CACHE["__schema__"] = "1"
        if self.pg.vector_oid is None:   # a new database: the extension exists only now
            rows = self.pg.query("SELECT oid FROM pg_type WHERE typname = 'vector'")
            self.pg.vector_oid = int(rows[0]["oid"]) if rows else None
        self.pg.query(f"SET hnsw.ef_search = {int(store.get('efSearch', 200))}; "
                      "SET hnsw.iterative_scan = relaxed_order")

    def all(self, sql, *params):
        if sql.strip().upper().startswith("PRAGMA"):
            return self._pragma(sql)
        return self.pg.execute(translate(sql), params)[0]

    def get(self, sql, *params):
        rows = self.all(sql, *params)
        return rows[0] if rows else None

    def run(self, sql, *params):
        if sql.strip().upper().startswith("PRAGMA"):
            return None
        return self.pg.execute(translate(sql), params)

    def run_named(self, sql, params: dict):
        names = []

        def repl(m):
            names.append(m.group(1))
            return "?"
        return self.run(re.sub(r":([A-Za-z_]\w*)", repl, sql), *[params[n] for n in names])

    def exec(self, sql):
        self.pg.query(sql)

    executescript = exec

    def execute(self, sql, params=()):
        return self.run(sql, *params)

    @contextmanager
    def transaction(self):
        self.pg.query("BEGIN")
        try:
            yield
        except BaseException:
            self.pg.query("ROLLBACK")
            raise
        self.pg.query("COMMIT")

    def close(self):
        self.pg.close()

    def _pragma(self, sql):
        if "database_list" in sql:
            return [{"name": "main", "file": f"postgres://{self.store.get('host')}:{self.store.get('port')}"}]
        raise PgError({"M": f"{sql.strip()} is SQLite-only; the Postgres store does not support it"})


# ── full-text and vectors: the operations that differ in kind ────────────────

_ALNUM = re.compile(r"[a-z0-9]+")


def tsquery(term: str, joiner: str = "OR") -> str:
    """Prefix query: each query word's parts ANDed; words ORed (any term) or ANDed (all terms)."""
    from .query_search import whole_token
    words = []
    for raw in str(term).split():
        parts = _ALNUM.findall(raw.lower())
        if parts:
            # R-VAULT-007.C15: a short capitalised name or a term with a digit is whole tokens, in order.
            whole = whole_token(raw)
            suffix = "" if whole else ":*"
            # A multi-part token (vg-embed, ts_rank_cd) is one word split by the parser: with
            # VG_PG_PHRASE_PARTS=1 its parts must be adjacent (<->), as FTS5 treats a quoted token (VP-1).
            joint = " <-> " if whole or os.environ.get("VG_PG_PHRASE_PARTS") == "1" else " & "
            words.append("(" + joint.join(f"{p}{suffix}" for p in parts) + ")" if len(parts) > 1 else f"{parts[0]}{suffix}")
    if joiner == "PHRASE":   # adjacent words, in order (VP-9)
        return " <-> ".join(dict.fromkeys(words)) or "''"
    return (" & " if joiner == "AND" else " | ").join(dict.fromkeys(words)) or "''"


def _rank_fn() -> str:
    """ts_rank (default) or ts_rank_cd (cover density: rewards query terms close together) with
    VG_PG_RANK=cd — the VP-1 experiment."""
    return "ts_rank_cd" if os.environ.get("VG_PG_RANK") == "cd" else "ts_rank"


def _tsv() -> tuple[str, str]:
    """(column, text-search configuration). An English-stemmed column was measured and did not help
    (VP-1, 2026-11-16: 48 vs 50 top-5 with the BM25 re-rank), so there is one: tsv / simple."""
    return "tsv", os.environ.get("VG_PG_FTS_CONFIG") or FTS_CONFIG


def fts_rows(db, term, limit, keywords, folders, include_daily, daily_prefix, joiner="OR", projects=()):
    col, conf = _tsv()
    extra, args = [], [conf, tsquery(term, joiner)]
    for kw in keywords:
        extra.append("AND n.path IN (SELECT path FROM keywords WHERE keyword = ?)")
        args.append(kw)
    if projects:
        extra.append("AND n.path IN (SELECT path FROM projects WHERE project IN ("
                     + ", ".join("?" for _ in projects) + "))")
        args += list(projects)
    for folder in folders:
        extra.append("AND substr(n.path, 1, ?::int) <> ?")
        args += [len(folder), folder]
    if not include_daily:
        extra.append("AND n.type <> 'daily' AND substr(n.path, 1, ?::int) <> ?")
        args += [len(daily_prefix), daily_prefix]
    sql = f"""
    SELECT n.path, n.title, n.type, n.area, n.project, n.projects, n.status, n.confidence, n.tags, n.keywords, n.summary,
           n.word_count, n.updated_at, f.title AS f_title, f.tags AS f_tags, f.headings AS f_headings,
           f.body AS f_body, -{_rank_fn()}(f.{col}, q, 1) AS fts_rank
    FROM node_fts f JOIN nodes n ON n.path = f.path, to_tsquery(?::regconfig, ?) q
    WHERE f.{col} @@ q {' '.join(extra)}
    ORDER BY fts_rank, n.path LIMIT ?"""
    # VP-1, measured 2026-11-16 (hybrid, 131 questions): hit@5 58 -> 65, hit@1 27 -> 42, MRR 0.308 -> 0.398,
    # seed latency 209 -> 162 ms. On by default for the Postgres store; VG_PG_IDF=0 / VG_PG_TRGM=0 to compare.
    idf = os.environ.get("VG_PG_IDF", "1") != "0"
    if idf:
        # VP-1: ts_rank has no inverse document frequency and the `simple` configuration keeps
        # stopwords, so "how", "the" and "does" decided the order of natural-language questions.
        # Drop stopwords from the query, take a wide window, and re-rank it by field-weighted IDF.
        from .query import STOPWORDS
        kept = [w for w in str(term).split() if _ALNUM.findall(w.lower()) and
                not (len(_ALNUM.findall(w.lower())) == 1 and _ALNUM.findall(w.lower())[0] in STOPWORDS)]
        if kept:
            args[1] = tsquery(" ".join(kept), joiner)
        term_words = [tuple(_ALNUM.findall(w.lower())) for w in (kept or str(term).split())]
        term_words = [w for w in dict.fromkeys(term_words) if w]
    # 400 measured best (52 top-5 full-text hits; 200: 50, 800: 51).
    window = max(limit, int(os.environ.get("VG_PG_WINDOW") or 400)) if idf and limit and limit > 0 else limit
    # to_tsquery comes first in FROM, so its placeholder is $1: keep the argument order.
    try:
        rows = db.all(sql, *args, window)
    except PgError:
        rows = []
    if idf and rows:
        rows = _idf_rerank(db, rows, term_words)[:limit] if limit and limit > 0 else _idf_rerank(db, rows, term_words)
    if os.environ.get("VG_PG_TRGM", "1") != "0":
        rows = _literal_first(db, term, rows, extra, args[2:], limit)
    return rows


_TEXT_EXPR = "(f.title || ' ' || f.headings || ' ' || f.body)"   # matches idx_node_fts_text_trgm
_DF: dict = {}


def _literal_tokens(term: str) -> list[str]:
    """Tokens a reader means literally: four or more characters with punctuation inside
    (paths, URLs, identifiers, `2028/2029`), trailing sentence punctuation removed."""
    out = []
    for t in str(term).split():
        t = t.rstrip(".,;:!?")
        if len(t) >= 4 and re.search(r"[^\w]", t) and re.search(r"\w", t):
            out.append(t)
    return out


def _literal_first(db, term, rows, extra, filter_args, limit):
    """VP-1 (default; VG_PG_TRGM=0 turns it off): notes containing every literal token verbatim come first, found through the
    trigram index on title + headings + body; the tsvector parser splits such tokens into parts."""
    tokens = _literal_tokens(term)
    if not tokens:
        return rows
    likes = " ".join(f"AND {_TEXT_EXPR} ILIKE ?" for _ in tokens)
    pats = ["%" + re.sub(r"([%_\\])", r"\\\1", t) + "%" for t in tokens]
    sql = f"""
    SELECT n.path, n.title, n.type, n.area, n.project, n.projects, n.status, n.confidence, n.tags, n.keywords, n.summary,
           n.word_count, n.updated_at, f.title AS f_title, f.tags AS f_tags, f.headings AS f_headings,
           f.body AS f_body, 0.0 AS fts_rank
    FROM node_fts f JOIN nodes n ON n.path = f.path
    WHERE TRUE {likes} {' '.join(extra)}
    ORDER BY n.path LIMIT ?"""
    try:
        lit = db.all(sql, *pats, *filter_args, limit if limit and limit > 0 else 200)
    except PgError:
        return rows
    if not lit:
        return rows
    best = max((abs(r["fts_rank"] or 0) for r in rows), default=0) or 1.0
    seen = {r["path"] for r in lit}
    for r in lit:
        r["fts_rank"] = -(best * 2)
    return lit + [r for r in rows if r["path"] not in seen]


def _df(db, word: tuple) -> tuple[int, int]:
    key = word
    if key not in _DF:
        col, cfg = _tsv()
        q = " & ".join(f"{p}:*" for p in word)
        try:
            if "_N" not in _DF:
                _DF["_N"] = db.get("SELECT COUNT(*) AS c FROM node_fts")["c"]
            _DF[key] = db.get(f"SELECT COUNT(*) AS c FROM node_fts WHERE {col} @@ to_tsquery(?::regconfig, ?)", cfg, q)["c"]
        except PgError:
            _DF[key] = 0
    return _DF[key], _DF.get("_N", 1)


def _idf_rerank(db, rows, words):
    """BM25 over the window (k1 1.2, b 0.75) with field-weighted term frequency — title 8, tags 6,
    headings 4, body 1, the SQLite bm25 weights — so Postgres ranks like FTS5 does (VP-1)."""
    import math
    k1, b = 1.2, 0.75
    if "_AVG" not in _DF:
        try:
            _DF["_AVG"] = float(db.get("SELECT AVG(word_count) AS a FROM nodes")["a"] or 300)
        except PgError:
            _DF["_AVG"] = 300.0
    avg = _DF["_AVG"] or 300.0
    weights = {}
    for w in words:
        df, n = _df(db, w)
        weights[w] = math.log(1 + (n - df + 0.5) / (df + 0.5))
    pats = {w: re.compile(r"(?<![a-z0-9])" + r"[a-z0-9]*".join(re.escape(p) for p in w)) for w in words}
    scored = []
    for i, r in enumerate(rows):
        fields = [((r.get("f_title") or "").lower(), 8.0), ((r.get("f_tags") or "").lower(), 6.0),
                  ((r.get("f_headings") or "").lower(), 4.0), ((r.get("f_body") or "").lower(), 1.0)]
        norm = k1 * (1 - b + b * ((r.get("word_count") or avg) / avg))
        score = 0.0
        for w in words:
            tf = sum(fw * len(pats[w].findall(text)) for text, fw in fields)
            if tf:
                score += weights[w] * tf * (k1 + 1) / (tf + norm)
        r["fts_rank"] = -score
        scored.append((-score, i, r))
    scored.sort(key=lambda x: (x[0], x[1]))
    return [r for _, _, r in scored]


def _array(paths) -> str:
    return "{" + ",".join('"' + p.replace("\\", "\\\\").replace('"', '\\"') + '"' for p in paths) + "}"


def _vec_text(blob: bytes) -> str:
    from array import array
    a = array("f")
    a.frombytes(blob)
    return "[" + ",".join(repr(x) for x in a) + "]"


def vector_hits(db, query_vec: bytes, k=300, paths=None, exact=False):
    """Chunks nearest the query vector. HNSW by default (iterative scan keeps filtered queries full);
    exact=True forces a sequential scan (store.vectorIndex "exact")."""
    q = _vec_text(query_vec)
    sql = "SELECT c.path, c.idx, c.heading, 1 - (c.vec <=> ?::vector) AS score FROM chunks c WHERE c.vec IS NOT NULL"
    args = [q]
    if paths is not None:
        sql += " AND c.path = ANY(?::text[])"
        args.append(_array(paths))
    sql += f" ORDER BY {'(c.vec <=> ?::vector) + 0' if exact else 'c.vec <=> ?::vector'} LIMIT ?"
    return db.all(sql, *args, q, k)


def note_hits(db, vec: bytes, k=5, exclude=()):
    q = _vec_text(vec)
    return db.all("SELECT path, 0 AS idx, '' AS heading, 1 - (vec <=> ?::vector) AS score FROM note_vectors "
                  "WHERE NOT (path = ANY(?::text[])) ORDER BY vec <=> ?::vector LIMIT ?", q, _array(exclude), q, k)


def note_pairs(db, lo, hi):
    return db.all("SELECT a.path AS a, b.path AS b, 1 - (a.vec <=> b.vec) AS score FROM note_vectors a "
                  "JOIN note_vectors b ON a.path < b.path WHERE 1 - (a.vec <=> b.vec) >= ? AND "
                  "1 - (a.vec <=> b.vec) < ? ORDER BY score DESC", lo, hi)


def vec_param(blob):
    return None if blob is None else _vec_text(blob)


def set_vector_dim(db, dim: int) -> None:
    """Retype the vector columns for an embedding model of another dimension (0.13: bge-small 384 →
    arctic-embed-m 768). Called by vectors.check_model after it has cleared every vector, so no value is
    converted; the HNSW indexes are rebuilt on the new type."""
    dim = int(dim)
    row = db.get("SELECT format_type(atttypid, atttypmod) AS t FROM pg_attribute "
                 "WHERE attrelid = 'chunks'::regclass AND attname = 'vec'")
    if row and row["t"] == f"vector({dim})":
        return
    db.run("DROP INDEX IF EXISTS idx_chunks_hnsw")
    db.run("DROP INDEX IF EXISTS idx_note_vectors_hnsw")
    db.run("DELETE FROM note_vectors")
    db.run(f"ALTER TABLE chunks ALTER COLUMN vec TYPE vector({dim}) USING NULL")
    db.run(f"ALTER TABLE note_vectors ALTER COLUMN vec TYPE vector({dim}) USING NULL")
    db.run("CREATE INDEX IF NOT EXISTS idx_chunks_hnsw ON chunks USING hnsw (vec vector_cosine_ops)")
    db.run("CREATE INDEX IF NOT EXISTS idx_note_vectors_hnsw ON note_vectors USING hnsw (vec vector_cosine_ops)")
