"""SQLite schema and connection management.

One index file at the configured `db` path; schema changes are additive migrations, so
an index written by an earlier version stays readable.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA_VERSION = 4

SCHEMA_SQL = """
  CREATE TABLE IF NOT EXISTS nodes (
    path        TEXT PRIMARY KEY,
    title       TEXT NOT NULL,
    type        TEXT NOT NULL DEFAULT '',
    area        TEXT NOT NULL DEFAULT '',
    project     TEXT NOT NULL DEFAULT '',
    projects    TEXT NOT NULL DEFAULT '[]',
    status      TEXT NOT NULL DEFAULT 'active',
    confidence  TEXT NOT NULL DEFAULT 'derived',
    source      TEXT NOT NULL DEFAULT '',
    tags        TEXT NOT NULL DEFAULT '[]',
    keywords    TEXT NOT NULL DEFAULT '[]',
    summary     TEXT NOT NULL DEFAULT '',
    word_count  INTEGER NOT NULL DEFAULT 0,
    created     TEXT NOT NULL DEFAULT '',
    updated_at  TEXT NOT NULL,
    content_hash TEXT NOT NULL DEFAULT '',
    indexed_at  TEXT NOT NULL DEFAULT (datetime('now'))
  );

  CREATE INDEX IF NOT EXISTS idx_nodes_area    ON nodes(area);
  CREATE INDEX IF NOT EXISTS idx_nodes_type    ON nodes(type);
  CREATE INDEX IF NOT EXISTS idx_nodes_project ON nodes(project);
  CREATE INDEX IF NOT EXISTS idx_nodes_status  ON nodes(status);

  CREATE TABLE IF NOT EXISTS edges (
    src_path   TEXT NOT NULL REFERENCES nodes(path) ON DELETE CASCADE,
    dst_path   TEXT NOT NULL,
    rel        TEXT NOT NULL DEFAULT 'relates-to',
    weight     REAL NOT NULL DEFAULT 0.25,
    link_text  TEXT NOT NULL DEFAULT '',
    is_embed   INTEGER NOT NULL DEFAULT 0,
    annotated  INTEGER NOT NULL DEFAULT 0,
    note       TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (src_path, dst_path, rel)
  );

  CREATE INDEX IF NOT EXISTS idx_edges_src ON edges(src_path);
  CREATE INDEX IF NOT EXISTS idx_edges_dst ON edges(dst_path);
  CREATE INDEX IF NOT EXISTS idx_edges_rel ON edges(rel);

  CREATE TABLE IF NOT EXISTS tags (
    path TEXT NOT NULL REFERENCES nodes(path) ON DELETE CASCADE,
    tag  TEXT NOT NULL,
    PRIMARY KEY (path, tag)
  );

  CREATE INDEX IF NOT EXISTS idx_tags_tag ON tags(tag);

  -- Keywords are a deliberately narrower vocabulary than tags. Tags accumulate
  -- organically and are used for browsing; keywords are chosen to SCOPE a query,
  -- so a keyword filter is applied before ranking rather than as a score boost.
  CREATE TABLE IF NOT EXISTS keywords (
    path    TEXT NOT NULL REFERENCES nodes(path) ON DELETE CASCADE,
    keyword TEXT NOT NULL,
    PRIMARY KEY (path, keyword)
  );

  CREATE INDEX IF NOT EXISTS idx_keywords_keyword ON keywords(keyword);

  -- Projects a note belongs to (VP-6): specific metadata, not a topic scope. Ids are slugs
  -- defined in the vault's project inventory (Projects/projects.md).
  CREATE TABLE IF NOT EXISTS projects (
    path    TEXT NOT NULL REFERENCES nodes(path) ON DELETE CASCADE,
    project TEXT NOT NULL,
    PRIMARY KEY (path, project)
  );

  CREATE INDEX IF NOT EXISTS idx_projects_project ON projects(project);

  CREATE VIRTUAL TABLE IF NOT EXISTS node_fts USING fts5(
    path UNINDEXED,
    title,
    tags,
    headings,
    body,
    tokenize='porter ascii'
  );

  CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
  );

  CREATE TABLE IF NOT EXISTS issues (
    path    TEXT NOT NULL,
    kind    TEXT NOT NULL,
    detail  TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (path, kind, detail)
  );
"""


def _dict_row(cursor, row):
    return {d[0]: row[i] for i, d in enumerate(cursor.description)}


class Db:
    kind = "sqlite"
    """A thin wrapper giving better-sqlite3's shape: all / get / run / transaction."""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def all(self, sql: str, *params) -> list[dict]:
        return self.conn.execute(sql, _bind(params)).fetchall()

    def get(self, sql: str, *params):
        return self.conn.execute(sql, _bind(params)).fetchone()

    def run(self, sql: str, *params):
        return self.conn.execute(sql, _bind(params))

    def run_named(self, sql: str, params: dict):
        return self.conn.execute(sql, {k: _bind_one(v) for k, v in params.items()})

    def exec(self, sql: str):
        self.conn.executescript(sql)

    @contextmanager
    def transaction(self):
        self.conn.execute("BEGIN")
        try:
            yield
        except BaseException:
            self.conn.execute("ROLLBACK")
            raise
        self.conn.execute("COMMIT")

    def close(self):
        self.conn.close()


def _bind_one(v):
    # A boolean bound as a value is an error, not a silent 1/0: a note that produces one
    # fails to index rather than storing a value no reader expects.
    if isinstance(v, bool):
        raise TypeError("SQLite3 can only bind numbers, strings, bigints, buffers, and null")
    return v


def _bind(params):
    return tuple(_bind_one(p) for p in params)


_STORE: dict = {"kind": "sqlite"}


def configure_store(cfg: dict) -> None:
    """Select the index store for this process from cfg["store"] (sqlite | postgres)."""
    global _STORE
    _STORE = dict(cfg.get("store") or {"kind": "sqlite"})


def store_kind() -> str:
    return _STORE.get("kind", "sqlite")


def open_db(db_path: str, readonly: bool = False, create: bool | None = None) -> Db:
    if store_kind() == "postgres":
        from .pgstore import PgDb
        return PgDb(_STORE)
    if create is None:
        create = not readonly
    path = Path(db_path)
    if create:
        path.parent.mkdir(parents=True, exist_ok=True)
    if readonly:
        if not path.exists():
            raise sqlite3.OperationalError("unable to open database file")
        _upgrade_if_older(path)
        conn = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, isolation_level=None,
                               check_same_thread=False)
    else:
        conn = sqlite3.connect(str(path), isolation_level=None, check_same_thread=False)
    conn.row_factory = _dict_row
    for pragma in ("journal_mode = WAL", "synchronous = NORMAL", "foreign_keys = ON", "busy_timeout = 5000"):
        try:
            conn.execute(f"PRAGMA {pragma}")
        except sqlite3.DatabaseError:
            pass
    db = Db(conn)
    if not readonly:
        conn.executescript(SCHEMA_SQL)
        _migrate(db)
        set_meta(db, "schema_version", str(SCHEMA_VERSION))
    return db


def _upgrade_if_older(path: Path) -> None:
    """Readers open the index read-only, so an index written by an older version would never be
    migrated by a query. When its schema_version is older, open it once as a writer (which
    migrates). An index this process may not write is left as it is."""
    try:
        conn = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        try:
            row = conn.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
        finally:
            conn.close()
        if row is None or int(row[0]) >= SCHEMA_VERSION:
            return
        open_db(str(path)).close()
    except (sqlite3.Error, OSError, ValueError):
        pass


def _migrate(db: Db) -> None:
    def columns(table):
        return [r["name"] for r in db.all(f"PRAGMA table_info({table})")]

    node_cols = columns("nodes")
    node_adds = {
        "type": "TEXT NOT NULL DEFAULT ''",
        "project": "TEXT NOT NULL DEFAULT ''",
        "status": "TEXT NOT NULL DEFAULT 'active'",
        "confidence": "TEXT NOT NULL DEFAULT 'derived'",
        "source": "TEXT NOT NULL DEFAULT ''",
        "summary": "TEXT NOT NULL DEFAULT ''",
        "created": "TEXT NOT NULL DEFAULT ''",
        "content_hash": "TEXT NOT NULL DEFAULT ''",
        "keywords": "TEXT NOT NULL DEFAULT '[]'",
        "projects": "TEXT NOT NULL DEFAULT '[]'",
    }
    for col, decl in node_adds.items():
        if col not in node_cols:
            db.conn.execute(f"ALTER TABLE nodes ADD COLUMN {col} {decl}")
    if "projects" not in node_cols:
        _backfill_projects(db)

    edge_cols = columns("edges")
    edge_adds = {
        "rel": "TEXT NOT NULL DEFAULT 'relates-to'",
        "weight": "REAL NOT NULL DEFAULT 0.25",
        "annotated": "INTEGER NOT NULL DEFAULT 0",
        "note": "TEXT NOT NULL DEFAULT ''",
    }
    for col, decl in edge_adds.items():
        if col not in edge_cols:
            db.conn.execute(f"ALTER TABLE edges ADD COLUMN {col} {decl}")


def _backfill_projects(db: Db) -> None:
    """An index from before schema 4 has `project` but no `projects`: derive them once from the
    stored `project` value and the folder, so unchanged notes need no re-index."""
    import json
    from .projects import from_folder, normalise
    db.conn.execute("BEGIN")
    for r in db.all("SELECT path, project FROM nodes"):
        ids = normalise(r["project"]) or from_folder(r["path"])
        if not ids:
            continue
        db.run("UPDATE nodes SET projects = ? WHERE path = ?", json.dumps(ids), r["path"])
        for pid in ids:
            db.run("INSERT OR IGNORE INTO projects (path, project) VALUES (?, ?)", r["path"], pid)
    db.conn.execute("COMMIT")


def set_meta(db: Db, key: str, value) -> None:
    db.run("INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
           key, str(value))


def get_meta(db: Db, key: str, fallback=None):
    row = db.get("SELECT value FROM meta WHERE key = ?", key)
    return row["value"] if row and row.get("value") is not None else fallback
