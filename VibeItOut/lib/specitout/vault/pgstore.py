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
    words = []
    for w in str(term).lower().split():
        parts = _ALNUM.findall(w)
        if parts:
            words.append("(" + " & ".join(f"{p}:*" for p in parts) + ")" if len(parts) > 1 else f"{parts[0]}:*")
    return (" & " if joiner == "AND" else " | ").join(dict.fromkeys(words)) or "''"


def fts_rows(db, term, limit, keywords, folders, include_daily, daily_prefix, joiner="OR"):
    extra, args = [], [os.environ.get("VG_PG_FTS_CONFIG") or FTS_CONFIG, tsquery(term, joiner)]
    for kw in keywords:
        extra.append("AND n.path IN (SELECT path FROM keywords WHERE keyword = ?)")
        args.append(kw)
    for folder in folders:
        extra.append("AND substr(n.path, 1, ?::int) <> ?")
        args += [len(folder), folder]
    if not include_daily:
        extra.append("AND n.type <> 'daily' AND substr(n.path, 1, ?::int) <> ?")
        args += [len(daily_prefix), daily_prefix]
    sql = f"""
    SELECT n.path, n.title, n.type, n.area, n.project, n.status, n.confidence, n.tags, n.keywords, n.summary,
           n.word_count, n.updated_at, f.title AS f_title, f.tags AS f_tags, f.headings AS f_headings,
           f.body AS f_body, -ts_rank(f.tsv, q, 1) AS fts_rank
    FROM node_fts f JOIN nodes n ON n.path = f.path, to_tsquery(?::regconfig, ?) q
    WHERE f.tsv @@ q {' '.join(extra)}
    ORDER BY fts_rank, n.path LIMIT ?"""
    # to_tsquery comes first in FROM, so its placeholder is $1: keep the argument order.
    try:
        return db.all(sql, *args, limit)
    except PgError:
        return []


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
