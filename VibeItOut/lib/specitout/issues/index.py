"""The issue index: one SQLite database for every project (process/issue-management.md).

An index, never a source of truth — it is always rebuildable from the `issues` branches,
so losing it costs a resync, not history. Its purpose is context economy: an agent asks
for summaries and filters here instead of reading whole issue files and threads.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from .model import lifecycle_of

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
  key TEXT PRIMARY KEY, path TEXT NOT NULL, name TEXT NOT NULL, backend TEXT NOT NULL,
  owner TEXT, repo TEXT, synced TEXT
);
CREATE TABLE IF NOT EXISTS workspace_members (
  workspace_id TEXT NOT NULL, workspace_name TEXT, project_key TEXT NOT NULL, role TEXT NOT NULL,
  PRIMARY KEY (workspace_id, project_key, role)
);
CREATE TABLE IF NOT EXISTS issues (
  project_key TEXT NOT NULL, id INTEGER NOT NULL,
  title TEXT NOT NULL, type TEXT, state TEXT, state_reason TEXT, lifecycle TEXT,
  labels TEXT NOT NULL DEFAULT '[]', assignees TEXT NOT NULL DEFAULT '[]', milestone TEXT,
  locked INTEGER NOT NULL DEFAULT 0, spec_version TEXT, spec_refs TEXT NOT NULL DEFAULT '[]',
  priority TEXT, depends_on TEXT NOT NULL DEFAULT '[]',
  links TEXT NOT NULL DEFAULT '[]',
  created TEXT, created_by TEXT, modified TEXT, modified_by TEXT NOT NULL DEFAULT '[]',
  closed TEXT, closed_by TEXT, forge TEXT, forge_number INTEGER, forge_url TEXT,
  body TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (project_key, id)
);
CREATE TABLE IF NOT EXISTS comments (
  project_key TEXT NOT NULL, issue_id INTEGER NOT NULL, id INTEGER NOT NULL,
  created TEXT, created_by TEXT, modified TEXT, modified_by TEXT NOT NULL DEFAULT '[]',
  forge_id TEXT, body TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (project_key, issue_id, id)
);
CREATE TABLE IF NOT EXISTS labels (
  project_key TEXT NOT NULL, issue_id INTEGER NOT NULL, label TEXT NOT NULL,
  PRIMARY KEY (project_key, issue_id, label)
);
CREATE INDEX IF NOT EXISTS idx_labels_label ON labels(label);
-- issue -> spec page, issue -> issue (possibly in another repo), issue -> vault note
CREATE TABLE IF NOT EXISTS relations (
  project_key TEXT NOT NULL, issue_id INTEGER NOT NULL,
  kind TEXT NOT NULL, rel TEXT NOT NULL, target TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_rel_target ON relations(kind, target);
-- where in the spec an issue was raised (R-DOC-006): lets a page's open issues be listed
-- with their placement data without reading a single issue file
CREATE TABLE IF NOT EXISTS anchors (
  project_key TEXT NOT NULL, issue_id INTEGER NOT NULL, page TEXT NOT NULL, anchor TEXT NOT NULL,
  PRIMARY KEY (project_key, issue_id)
);
CREATE INDEX IF NOT EXISTS idx_anchors_page ON anchors(project_key, page);
-- page notes (R-DOC-008..010), indexed by page so a thread never reads every note
CREATE TABLE IF NOT EXISTS notes (
  project_key TEXT NOT NULL, id INTEGER NOT NULL, page TEXT NOT NULL, anchor TEXT NOT NULL,
  promoted_to INTEGER, created TEXT, created_by TEXT, body TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (project_key, id)
);
CREATE INDEX IF NOT EXISTS idx_notes_page ON notes(project_key, page);
-- What sync last saw of each forge issue, so an unchanged issue costs no comment fetch.
-- A cache like everything here: losing it costs one full comparison, never a change.
CREATE TABLE IF NOT EXISTS forge_seen (
  project_key TEXT NOT NULL, issue_id INTEGER NOT NULL, updated TEXT, comments INTEGER,
  PRIMARY KEY (project_key, issue_id)
);
CREATE VIRTUAL TABLE IF NOT EXISTS issues_fts USING fts5(
  project_key UNINDEXED, issue_id UNINDEXED, title, body, comments, tokenize='porter ascii'
);
"""


# Columns added after the first release. `CREATE TABLE IF NOT EXISTS` leaves an existing
# database alone, so new columns are added here; the index is a rebuildable cache, but a
# missing column would break every read until someone noticed.
ADDED_COLUMNS = {"issues": [("priority", "TEXT"), ("depends_on", "TEXT NOT NULL DEFAULT '[]'"),
                            # Two-way sync state (R-ISSUE-006, R-ISSUE-025): what is not yet
                            # pushed, and which fields are conflicted. Field names only.
                            ("pending", "TEXT NOT NULL DEFAULT '[]'"),
                            ("conflicts", "TEXT NOT NULL DEFAULT '[]'")],
                 "projects": [("queue_changed", "TEXT"),
                              # The last sync's outcome, shown on the project card (R-ISSUE-026).
                              ("sync_succeeded", "TEXT"), ("sync_failed", "TEXT"),
                              ("sync_error", "TEXT")]}


def _migrate(conn) -> None:
    for table, columns in ADDED_COLUMNS.items():
        present = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
        for name, decl in columns:
            if name not in present:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")


def connect(db_path: str) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    with conn:
        _migrate(conn)
    return conn


def _j(v) -> str:
    return json.dumps(v if v is not None else [], ensure_ascii=False)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _as_list(v) -> list:
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def touch_queue(conn, project) -> None:
    """Record in the database that the project's work queue changed (R-ISSUE-023).

    The queue lives on the issues branch, not in the index, so without this a queue write
    would change nothing the app watches; the app learns of every issue change by watching
    this database, which every client write therefore has to update."""
    with conn:
        register_project(conn, project)
        conn.execute("UPDATE projects SET queue_changed=? WHERE key=?", (_now(), project.key))


def register_project(conn, project) -> None:
    conn.execute(
        "INSERT INTO projects (key, path, name, backend, owner, repo) VALUES (?,?,?,?,?,?) "
        "ON CONFLICT(key) DO UPDATE SET path=excluded.path, name=excluded.name, "
        "backend=excluded.backend, owner=excluded.owner, repo=excluded.repo",
        (project.key, str(project.root), project.name, project.backend, project.owner, project.repo))
    conn.execute("DELETE FROM workspace_members WHERE project_key=?", (project.key,))
    for ws in project.workspaces:
        conn.execute("INSERT OR IGNORE INTO workspace_members VALUES (?,?,?,?)",
                     (ws["id"], ws["name"], project.key, ws["role"]))


def _relations(project_key: str, n: int, values: dict) -> list[tuple]:
    rows = []
    for ref in _as_list(values.get("spec-refs")):
        rows.append((project_key, n, "spec", "spec-ref", str(ref)))
    # Dependencies are relations too, so "what waits on this issue?" is one indexed query.
    for ref in _as_list(values.get("depends-on")):
        rows.append((project_key, n, "issue", "depends-on", str(ref)))
    for link in _as_list(values.get("links")):
        if not isinstance(link, dict) or not link.get("target"):
            continue
        target = str(link["target"])
        kind = "vault" if target.startswith("vault:") else "note" if target.startswith("note:") else "issue"
        rows.append((project_key, n, kind, str(link.get("rel") or "relates-to"),
                     target[len("vault:"):] if kind == "vault" else target))
    return rows


def _sync_state(v: dict, comments: list) -> tuple[list[str], list[str]]:
    """(pending, conflicted field names) for a forge-backed issue; empty for a local one.

    A comment with no `forge-id` on a forge-backed issue has not been pushed yet. That is
    read from the comment files rather than the issue's `pending` field, which only sync
    rewrites: a comment written while the forge is down is pending from the moment it is
    committed (R-ISSUE-006)."""
    if not v.get("forge"):
        return [], []
    pending = [str(x) for x in _as_list(v.get("pending")) if not str(x).startswith("comment-")]
    pending += [f"comment-{c.values['id']}" for c in comments if c.values.get("forge-id") is None]
    conflicts = v.get("conflicts")
    return pending, sorted(str(k) for k in conflicts) if isinstance(conflicts, dict) else []


def upsert_issue(conn, project_key: str, issue, comments: list) -> None:
    v = issue.values
    n = int(v["id"])
    labels = [str(x) for x in _as_list(v.get("labels"))]
    pending, conflicts = _sync_state(v, comments)
    for table in ("issues", "comments", "labels", "relations", "anchors"):
        col = "id" if table == "issues" else "issue_id"
        conn.execute(f"DELETE FROM {table} WHERE project_key=? AND {col}=?", (project_key, n))
    conn.execute("DELETE FROM issues_fts WHERE project_key=? AND issue_id=?", (project_key, n))
    conn.execute(
        "INSERT INTO issues (project_key, id, title, type, state, state_reason, lifecycle, labels, "
        "assignees, milestone, locked, priority, depends_on, spec_version, spec_refs, links, created, "
        "created_by, modified, modified_by, closed, closed_by, forge, forge_number, forge_url, body, "
        "pending, conflicts) VALUES (" + ",".join("?" * 28) + ")",
        (project_key, n, str(v.get("title") or ""), v.get("type"), v.get("state"), v.get("state-reason"),
         lifecycle_of(labels), _j(labels), _j(_as_list(v.get("assignees"))), v.get("milestone"),
         1 if v.get("locked") else 0,
         None if v.get("priority") is None else str(v.get("priority")),
         _j([str(x) for x in _as_list(v.get("depends-on"))]),
         None if v.get("spec-version") is None else str(v.get("spec-version")),
         _j([str(x) for x in _as_list(v.get("spec-refs"))]),
         _j([x for x in _as_list(v.get("links")) if isinstance(x, dict)]),
         v.get("created"), v.get("created-by"), v.get("modified"), _j(_as_list(v.get("modified-by"))),
         v.get("closed"), v.get("closed-by"), v.get("forge"), v.get("forge-number"), v.get("forge-url"),
         issue.body, _j(pending), _j(conflicts)))
    for label in labels:
        conn.execute("INSERT OR IGNORE INTO labels VALUES (?,?,?)", (project_key, n, label))
    conn.executemany("INSERT INTO relations VALUES (?,?,?,?,?)", _relations(project_key, n, v))
    anchor = v.get("anchor")
    if isinstance(anchor, dict) and anchor.get("page"):
        conn.execute("INSERT INTO anchors VALUES (?,?,?,?)",
                     (project_key, n, str(anchor["page"]), json.dumps(anchor, ensure_ascii=False)))
    for c in comments:
        cv = c.values
        conn.execute("INSERT INTO comments (project_key, issue_id, id, created, created_by, modified, "
                     "modified_by, forge_id, body) VALUES (?,?,?,?,?,?,?,?,?)",
                     (project_key, n, int(cv["id"]), cv.get("created"), cv.get("created-by"),
                      cv.get("modified"), _j(_as_list(cv.get("modified-by"))),
                      None if cv.get("forge-id") is None else str(cv.get("forge-id")), c.body))
    conn.execute("INSERT INTO issues_fts VALUES (?,?,?,?,?)",
                 (project_key, n, str(v.get("title") or ""), issue.body,
                  "\n\n".join(c.body for c in comments)))


def upsert_note(conn, project_key: str, note) -> None:
    v = note.values
    promoted = v.get("promoted-to")
    conn.execute("INSERT OR REPLACE INTO notes VALUES (?,?,?,?,?,?,?,?)",
                 (project_key, int(v["id"]), str(v.get("page") or ""),
                  json.dumps(v.get("anchor") if isinstance(v.get("anchor"), dict) else {}, ensure_ascii=False),
                  int(promoted) if isinstance(promoted, int) else None,
                  v.get("created"), v.get("created-by"), note.body))


def _reindex_notes(conn, project_key: str, store) -> None:
    conn.execute("DELETE FROM notes WHERE project_key=?", (project_key,))
    for n in store.note_ids():
        upsert_note(conn, project_key, store.read_note(n))


def reindex_notes(conn, project_key: str, store) -> None:
    with conn:
        _reindex_notes(conn, project_key, store)


def reindex_project(conn, project, store) -> int:
    """Replace a project's rows with what is on its branch. Returns the issue count."""
    with conn:
        register_project(conn, project)
        for table in ("issues", "comments", "labels", "relations", "anchors"):
            conn.execute(f"DELETE FROM {table} WHERE project_key=?", (project.key,))
        conn.execute("DELETE FROM issues_fts WHERE project_key=?", (project.key,))
        ids = store.issue_ids()
        for n in ids:
            upsert_issue(conn, project.key, store.read_issue(n), store.read_comments(n))
        _reindex_notes(conn, project.key, store)
        conn.execute("UPDATE projects SET synced=? WHERE key=?", (_now(), project.key))
    return len(ids)


def summary(row: sqlite3.Row, comment_count: int, anchor: str | None = None) -> dict:
    out = {
        "project": row["project_key"], "id": row["id"], "title": row["title"], "type": row["type"],
        "state": row["state"], "lifecycle": row["lifecycle"],
        "labels": json.loads(row["labels"]), "spec_refs": json.loads(row["spec_refs"]),
        "priority": row["priority"], "depends_on": json.loads(row["depends_on"]),
        "comments": comment_count,
    }
    if anchor:   # only anchored issues carry the key, so other summaries are unchanged
        out["anchor"] = json.loads(anchor)
    keys = row.keys()
    pending = json.loads(row["pending"]) if "pending" in keys and row["pending"] else []
    conflicts = json.loads(row["conflicts"]) if "conflicts" in keys and row["conflicts"] else []
    if pending or conflicts:   # likewise: only an issue with sync state to show carries it
        out["sync"] = {"pending": pending, "conflicts": conflicts}
    return out


def record_sync(conn, project, error: str | None = None) -> None:
    """The outcome of one sync of a project. A failure is kept until a sync succeeds."""
    with conn:
        register_project(conn, project)
        if error is None:
            conn.execute("UPDATE projects SET sync_succeeded=?, sync_error=NULL WHERE key=?",
                         (_now(), project.key))
        else:
            conn.execute("UPDATE projects SET sync_failed=?, sync_error=? WHERE key=?",
                         (_now(), error, project.key))


def sync_status(conn, project_key: str) -> dict:
    row = conn.execute("SELECT * FROM projects WHERE key=?", (project_key,)).fetchone()
    counts = conn.execute(
        "SELECT SUM(pending != '[]') AS pending, SUM(conflicts != '[]') AS conflicted "
        "FROM issues WHERE project_key=?", (project_key,)).fetchone()
    return {"last_success": row["sync_succeeded"] if row else None,
            "last_failure": row["sync_failed"] if row else None,
            "error": row["sync_error"] if row else None,
            "pending": int(counts["pending"] or 0), "conflicted": int(counts["conflicted"] or 0)}


def forge_seen(conn, project_key: str) -> dict:
    return {r["issue_id"]: (r["updated"], r["comments"]) for r in conn.execute(
        "SELECT * FROM forge_seen WHERE project_key=?", (project_key,))}


def set_forge_seen(conn, project_key: str, seen: dict) -> None:
    """`seen[n]` None forgets issue n, so the next sync compares it in full."""
    with conn:
        for n, mark in seen.items():
            if mark is None:
                conn.execute("DELETE FROM forge_seen WHERE project_key=? AND issue_id=?", (project_key, n))
            else:
                conn.execute("INSERT OR REPLACE INTO forge_seen VALUES (?,?,?,?)",
                             (project_key, n, mark[0], mark[1]))


def anchor_json(conn, project_key: str, n: int) -> str | None:
    row = conn.execute("SELECT anchor FROM anchors WHERE project_key=? AND issue_id=?",
                       (project_key, n)).fetchone()
    return row["anchor"] if row else None


def query(conn, *, project_keys: list[str] | None = None, state: str = "open", label: str | None = None,
          issue_type: str | None = None, spec_ref: str | None = None, text: str | None = None,
          anchor_page: str | None = None, priority: str | None = None,
          sync_state: str | None = None, limit: int = 200) -> list[dict]:
    where, params = [], []
    if sync_state == "pending":
        where.append("i.pending != '[]'")
    elif sync_state == "conflicted":
        where.append("i.conflicts != '[]'")
    if project_keys is not None:
        if not project_keys:
            return []
        where.append(f"i.project_key IN ({','.join('?' * len(project_keys))})")
        params += project_keys
    if state != "all":
        where.append("i.state = ?")
        params.append(state)
    if issue_type:
        where.append("i.type = ?")
        params.append(issue_type)
    if label:
        where.append("EXISTS (SELECT 1 FROM labels l WHERE l.project_key=i.project_key "
                     "AND l.issue_id=i.id AND l.label=?)")
        params.append(label)
    if spec_ref:
        # A page path matches the page and any requirement anchor within it.
        where.append("EXISTS (SELECT 1 FROM relations r WHERE r.project_key=i.project_key "
                     "AND r.issue_id=i.id AND r.kind='spec' AND (r.target=? OR r.target LIKE ?))")
        params += [spec_ref, spec_ref.split("#")[0] + "#%" if "#" not in spec_ref else spec_ref]
    if priority:
        where.append("i.priority = ?")
        params.append(priority)
    if anchor_page:
        where.append("a.page = ?")
        params.append(anchor_page)
    if text:
        where.append("EXISTS (SELECT 1 FROM issues_fts f WHERE f.project_key=i.project_key "
                     "AND f.issue_id=i.id AND issues_fts MATCH ?)")
        params.append(_fts_query(text))
    sql = ("SELECT i.*, a.anchor AS anchor_json, (SELECT COUNT(*) FROM comments c "
           "WHERE c.project_key=i.project_key AND c.issue_id=i.id) AS n_comments FROM issues i "
           "LEFT JOIN anchors a ON a.project_key=i.project_key AND a.issue_id=i.id")
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY i.project_key, i.id LIMIT ?"
    params.append(limit)
    with closing(conn.execute(sql, params)) as cur:
        return [summary(r, r["n_comments"], r["anchor_json"]) for r in cur.fetchall()]


def _fts_query(text: str) -> str:
    """Quote each term so user text can never be parsed as FTS5 query syntax."""
    terms = [t for t in text.replace('"', " ").split() if t]
    return " ".join(f'"{t}"' for t in terms) or '""'


def issue_row(conn, project_key: str, n: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM issues WHERE project_key=? AND id=?", (project_key, n)).fetchone()


def comment_rows(conn, project_key: str, n: int) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM comments WHERE project_key=? AND issue_id=? ORDER BY id",
                        (project_key, n)).fetchall()


def workspace_projects(conn, workspace: str) -> list[str]:
    rows = conn.execute("SELECT DISTINCT project_key FROM workspace_members WHERE workspace_id=? "
                        "OR workspace_name=?", (workspace, workspace)).fetchall()
    return [r["project_key"] for r in rows]


def project_by_name(conn, name: str) -> str | None:
    row = conn.execute("SELECT key FROM projects WHERE name=? OR key=?", (name, name)).fetchone()
    return row["key"] if row else None


def note_dict(r: sqlite3.Row) -> dict:
    return {"id": r["id"], "page": r["page"], "anchor": json.loads(r["anchor"]),
            "promoted_to": r["promoted_to"], "created": r["created"], "created_by": r["created_by"],
            "body": r["body"]}


def note_rows(conn, project_key: str, page: str) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM notes WHERE project_key=? AND page=? ORDER BY id",
                        (project_key, page)).fetchall()


def note_count(conn, project_key: str) -> int:
    return conn.execute("SELECT COUNT(*) FROM notes WHERE project_key=?", (project_key,)).fetchone()[0]


def promoted_from(conn, project_key: str, note_id: int) -> int | None:
    row = conn.execute("SELECT issue_id FROM relations WHERE project_key=? AND kind='note' "
                       "AND rel='promoted-from' AND target=? ORDER BY issue_id LIMIT 1",
                       (project_key, f"note:{note_id}")).fetchone()
    return row["issue_id"] if row else None


def note_row(conn, project_key: str, n: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM notes WHERE project_key=? AND id=?", (project_key, n)).fetchone()
