"""Read-only inspection of the vault and its index: `vg tree`, `vg schema`, `vg sql`.

`tree` is the structure a person browses in the app (R-VAULT-035); `schema` and `sql` let
the app and agents see what the index actually holds (R-VAULT-036). None of them writes:
`sql` refuses anything that is not a single read *before* executing it, and runs it on a
read-only connection, so a gap in either check is covered by the other.
"""

from __future__ import annotations

import json
import re
import sqlite3

from ..config import is_read_only_path
from .db import open_db
from .jscompat import now_ms

SQL_DEFAULT_LIMIT = 200


# ── tree ─────────────────────────────────────────────────────────────────────


def tree(db, cfg) -> dict:
    """Every indexed note, grouped by folder, with read-only notes marked. Unlike the other
    inventories this applies the configured exclusions (R-VAULT-010): an excluded folder is
    not meant to be reached at all, by agents or by a person browsing."""
    ex = cfg.get("exclude") or {}
    ex_folders = tuple(ex.get("folders") or ())
    ex_tags = set(ex.get("tags") or ())
    rows = db.all("SELECT path, title, type, tags FROM nodes ORDER BY path")
    folders: dict[str, list] = {}
    count = 0
    for row in rows:
        path = row["path"]
        if ex_folders and path.startswith(ex_folders):
            continue
        if ex_tags:
            try:
                tags = json.loads(row["tags"] or "[]")
            except ValueError:
                tags = []
            if isinstance(tags, list) and any(t in ex_tags for t in tags):
                continue
        folder = path.rsplit("/", 1)[0] if "/" in path else ""
        folders.setdefault(folder, []).append({
            "path": path, "title": row["title"], "type": row["type"] or None,
            "read_only": is_read_only_path(path, cfg),
        })
        count += 1
    return {"count": count,
            "folders": [{"path": f, "notes": folders[f]} for f in sorted(folders)]}


# ── schema ───────────────────────────────────────────────────────────────────


def _quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def schema(db) -> dict:
    tables = db.all("SELECT name, type FROM sqlite_master WHERE type IN ('table') "
                    "AND name NOT LIKE 'sqlite_%' ORDER BY name")
    out = []
    for t in tables:
        name = t["name"]
        q = _quote_ident(name)
        try:
            columns = [{"name": c["name"], "type": c["type"], "notnull": bool(c["notnull"]),
                        "pk": bool(c["pk"])} for c in db.all(f"PRAGMA table_info({q})")]
        except sqlite3.DatabaseError:
            columns = []
        indexes = []
        try:
            for ix in db.all(f"PRAGMA index_list({q})"):
                cols = [c["name"] for c in db.all(f"PRAGMA index_info({_quote_ident(ix['name'])})")]
                indexes.append({"name": ix["name"], "columns": cols, "unique": bool(ix["unique"])})
        except sqlite3.DatabaseError:
            pass
        try:
            rows = db.get(f"SELECT COUNT(*) AS c FROM {q}")["c"]
        except sqlite3.DatabaseError:
            # FTS shadow tables and the like can refuse a count; say so rather than guess.
            rows = None
        entry = {"name": name, "columns": columns, "indexes": indexes}
        if rows is not None:
            entry["rows"] = rows
        out.append(entry)
    return {"tables": out}


# ── sql ──────────────────────────────────────────────────────────────────────

_READ_START = re.compile(r"\A(SELECT|WITH|VALUES|EXPLAIN)\b", re.IGNORECASE)
_WRITE_WORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|REPLACE|DROP|CREATE|ALTER|ATTACH|DETACH|VACUUM|REINDEX|ANALYZE|"
    r"BEGIN|COMMIT|ROLLBACK|SAVEPOINT|RELEASE)\b", re.IGNORECASE)


def _strip_sql_literals(sql: str) -> str:
    """Blank out string literals, quoted identifiers and comments, so a keyword inside a
    string ('… DELETE …') neither trips nor hides the checks."""
    out, i, n = [], 0, len(sql)
    while i < n:
        c = sql[i]
        if c in ("'", '"', "`", "["):
            close = "]" if c == "[" else c
            j = i + 1
            while j < n:
                if sql[j] == close:
                    if close != "]" and j + 1 < n and sql[j + 1] == close:
                        j += 2
                        continue
                    break
                j += 1
            out.append(" ")
            i = j + 1
        elif sql.startswith("--", i):
            j = sql.find("\n", i)
            i = n if j == -1 else j
            out.append(" ")
        elif sql.startswith("/*", i):
            j = sql.find("*/", i + 2)
            i = n if j == -1 else j + 2
            out.append(" ")
        else:
            out.append(c)
            i += 1
    return "".join(out)


def check_read_only_statement(sql: str):
    """None when `sql` is a single read; otherwise the reason it is refused."""
    stripped = _strip_sql_literals(sql).strip()
    body = stripped.rstrip(";").strip()
    if not body:
        return "sql requires a statement"
    if ";" in body:
        return "only a single statement is allowed"
    if not _READ_START.match(body):
        if re.match(r"\APRAGMA\b", body, re.IGNORECASE):
            if "=" in body:
                return "PRAGMA assignments are refused: vg sql is read-only"
            return None
        return "only a read (SELECT, WITH, VALUES, EXPLAIN or a PRAGMA query) is allowed: vg sql is read-only"
    m = _WRITE_WORDS.search(body)
    if m:
        return f"{m.group(1).upper()} is refused: vg sql is read-only"
    return None


def run_sql(cfg, statement, limit=None) -> dict:
    if statement is None or not str(statement).strip():
        return {"error": "sql requires a statement"}
    statement = str(statement)
    reason = check_read_only_statement(statement)
    if reason:
        return {"error": reason}
    limit = SQL_DEFAULT_LIMIT if limit is None else max(0, int(limit))
    started = now_ms()
    db = open_db(cfg["db"], readonly=True, create=False)
    try:
        # Belt and braces: the connection is read-only already; query_only refuses writes
        # even through a path the statement check did not foresee.
        try:
            db.conn.execute("PRAGMA query_only = ON")
        except sqlite3.DatabaseError:
            pass
        # Positional rows: a dict row would collapse two columns with the same name.
        db.conn.row_factory = None
        try:
            cursor = db.conn.execute(statement)
            columns = [d[0] for d in (cursor.description or [])]
            fetched = cursor.fetchmany(limit + 1) if columns else []
        except sqlite3.Error as err:
            return {"error": str(err)}
        truncated = len(fetched) > limit
        rows = [[_jsonable(v) for v in r] for r in fetched[:limit]]
        return {"columns": columns, "rows": rows, "count": len(rows), "truncated": truncated,
                "elapsed_ms": now_ms() - started}
    finally:
        db.close()


def _jsonable(v):
    if isinstance(v, (bytes, bytearray, memoryview)):
        return f"<blob {len(bytes(v))} bytes>"
    return v
