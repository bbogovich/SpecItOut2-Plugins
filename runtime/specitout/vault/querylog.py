"""Query transactions and relevance feedback, in database tables that outlive the index (R-VAULT-041).

Every read command gets a transaction id (`queryId`) printed in its output and recorded here with the
query, its options and every returned note. After an agent has used the results it reports which were
relevant: `sio-vault feedback <queryId> --useful <note> … | --none`. Precision is then measured against
what the agent was actually looking for, not guessed from the query text.

The tables live in their own SQLite file (`logDb`, default ~/.specitout/vault-log.sqlite), apart from the
index — whichever store holds the index (SQLite or Postgres) — so a rebuild, a deleted index or a
recreated container never loses them. VG_LOG_ENABLED=0 (evaluation, background polling) records nothing;
VG_LOG_DB points the tables at another file (the test suite uses a throwaway one, VP-11).

Actors starting with `test` (SPECITOUT_ACTOR=test:suite, test:app) are self-tests: recorded, but left out
of `stats`, `recent` and `vg curation` unless asked for (`--include-tests`), so they never count as use.
Queries that end in an error (an unknown keyword or project) are recorded too, with `error` set and no
results: to curation they are zero-result queries like any other (VP-12).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import secrets
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS queries (
  id TEXT PRIMARY KEY, ts TEXT NOT NULL, command TEXT NOT NULL, query TEXT NOT NULL DEFAULT '',
  args TEXT NOT NULL DEFAULT '{}', keyword TEXT NOT NULL DEFAULT '', retrieval TEXT NOT NULL DEFAULT '',
  match_mode TEXT NOT NULL DEFAULT '', ranking TEXT NOT NULL DEFAULT '', store TEXT NOT NULL DEFAULT '',
  returned INTEGER NOT NULL DEFAULT 0, best_similarity REAL, weak_match INTEGER NOT NULL DEFAULT 0,
  duration_ms INTEGER, session TEXT NOT NULL DEFAULT '', actor TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS idx_queries_ts ON queries(ts);
CREATE TABLE IF NOT EXISTS query_results (
  query_id TEXT NOT NULL REFERENCES queries(id) ON DELETE CASCADE, rank INTEGER NOT NULL, path TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'match', section TEXT, score REAL, similarity REAL, depth INTEGER, via_rel TEXT,
  PRIMARY KEY (query_id, path));
CREATE TABLE IF NOT EXISTS feedback (
  id INTEGER PRIMARY KEY AUTOINCREMENT, query_id TEXT NOT NULL REFERENCES queries(id) ON DELETE CASCADE,
  ts TEXT NOT NULL, returned INTEGER NOT NULL, useful TEXT NOT NULL DEFAULT '[]', useful_count INTEGER NOT NULL,
  none INTEGER NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT '', actor TEXT NOT NULL DEFAULT '',
  question TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS idx_feedback_query ON feedback(query_id);
CREATE TABLE IF NOT EXISTS reads (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, session TEXT NOT NULL DEFAULT '',
  path TEXT NOT NULL, section TEXT, query_id TEXT, rank INTEGER, role TEXT, how TEXT NOT NULL DEFAULT '',
  actor TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS idx_reads_query ON reads(query_id);
"""

# A read counts toward the session's latest query that returned the note, within this window.
READ_WINDOW_MIN = 60


def session_id() -> str:
    """The calling agent session. Claude Code exports CLAUDE_CODE_SESSION_ID to every shell it runs;
    CLAUDE_SESSION_ID and SPECITOUT_RUN (delegated runs) are the older and the other hosts' names.
    Before 2026-11-18 only the latter two were read, so every logged query had an empty session."""
    for k in ("CLAUDE_CODE_SESSION_ID", "CLAUDE_SESSION_ID", "SPECITOUT_RUN"):
        v = os.environ.get(k)
        if v:
            return v
    return ""


def log_path(cfg: dict) -> str:
    return os.path.expanduser(os.environ.get("VG_LOG_DB") or cfg.get("logDb")
                              or os.path.join("~", ".specitout", "vault-log.sqlite"))


TEST_ACTOR = "test"


def actor() -> str:
    return os.environ.get("SPECITOUT_ACTOR") or ""


def is_test_actor(value) -> bool:
    return str(value or "").lower().startswith(TEST_ACTOR)


def _not_test(alias: str = "") -> str:
    col = f"{alias}.actor" if alias else "actor"
    return f"lower({col}) NOT LIKE '{TEST_ACTOR}%'"


def enabled() -> bool:
    return os.environ.get("VG_LOG_ENABLED", "1").lower() not in ("0", "false", "no", "off")


def _open(cfg):
    p = log_path(cfg)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    con = sqlite3.connect(p, timeout=5, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode = WAL")
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    cols = {r["name"] for r in con.execute("PRAGMA table_info(queries)")}
    if "error" not in cols:
        con.execute("ALTER TABLE queries ADD COLUMN error TEXT NOT NULL DEFAULT ''")
    return con


def new_id() -> str:
    return dt.datetime.now().strftime("q%Y%m%d-%H%M%S-") + secrets.token_hex(3)


def record(cfg: dict, qid: str, command: str, query: str, args: dict, result: dict, duration_ms) -> None:
    """Store one query transaction and its returned notes. Never raises: logging must not fail a query."""
    if not enabled() or not isinstance(result, dict):
        return
    try:
        matches = result.get("matches") if "matches" in result else result.get("results") or []
        nodes = (result.get("graph") or {}).get("nodes") or result.get("nodes") or []
        ret = result.get("retrieval") or {}
        rows = [(i + 1, m["path"], "match", m.get("section"), m.get("score"), m.get("similarity"), 0, None)
                for i, m in enumerate(matches or []) if isinstance(m, dict) and m.get("path")]
        seen = {r[1] for r in rows}
        rows += [(len(rows) + j + 1, n["path"], "context", None, n.get("relevance") or n.get("score"), None,
                  n.get("depth"), n.get("viaRel") or n.get("via_rel"))
                 for j, n in enumerate(nodes) if isinstance(n, dict) and n.get("path") and n["path"] not in seen]
        con = _open(cfg)
        with con:
            con.execute("INSERT OR REPLACE INTO queries (id, ts, command, query, args, keyword, retrieval, match_mode, "
                        "ranking, store, returned, best_similarity, weak_match, duration_ms, session, actor, error) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (qid, dt.datetime.now().isoformat(timespec="seconds"), command, query or "",
                         json.dumps({k: v for k, v in (args or {}).items() if isinstance(v, (str, int, float, bool, list))
                                     and v not in ("", None)}, default=str),
                         ",".join(args.get("keyword") or []) if isinstance(args.get("keyword"), list) else str(args.get("keyword") or ""),
                         ret.get("mode", ""), result.get("match_mode") or "", result.get("ranking") or "",
                         (cfg.get("store") or {}).get("kind", "sqlite"), len(rows), ret.get("best_similarity"),
                         1 if ret.get("weak_match") else 0, duration_ms,
                         session_id(),
                         actor(), str(result.get("error") or "")))
            con.executemany("INSERT OR IGNORE INTO query_results (query_id, rank, path, role, section, score, similarity, "
                            "depth, via_rel) VALUES (?,?,?,?,?,?,?,?,?)", [(qid, *r) for r in rows])
        con.close()
    except Exception:
        pass


class FeedbackError(ValueError):
    pass


def feedback(cfg: dict, qid: str, useful: list, none: bool, note: str = "", question: str = "") -> dict:
    """R-VAULT-041, against the log tables: the id must exist; useful notes must be among its results.
    `question` is what the agent was actually trying to answer — the query is only how it searched — so a
    later analysis can judge relevance itself instead of trusting the count."""
    if not qid:
        raise FeedbackError("feedback needs a queryId (printed by every query as `queryId`)")
    if not (question or "").strip():
        raise FeedbackError("feedback needs --question \"<what you were trying to answer>\" — the analysis "
                            "judges relevance against it")
    if bool(useful) == bool(none):
        raise FeedbackError("give --useful <note> (one or more) or --none, not both and not neither")
    con = _open(cfg)
    try:
        q = con.execute("SELECT id FROM queries WHERE id = ?", (qid,)).fetchone()
        if not q:
            raise FeedbackError(f"no logged query {qid} (logging off, or older than the log)")
        paths = {r["path"] for r in con.execute("SELECT path FROM query_results WHERE query_id = ?", (qid,))}
        norm = []
        for u in useful:
            u = u if u.endswith(".md") else u + ".md"
            hit = u if u in paths else next((p for p in paths if p.endswith("/" + u) or p == u), None)
            if not hit:
                raise FeedbackError(f"{u} is not among the results of {qid}")
            norm.append(hit)
        with con:
            con.execute("INSERT INTO feedback (query_id, ts, returned, useful, useful_count, none, note, actor, question) "
                        "VALUES (?,?,?,?,?,?,?,?,?)",
                        (qid, dt.datetime.now().isoformat(timespec="seconds"), len(paths), json.dumps(sorted(set(norm))),
                         len(set(norm)), 1 if none else 0, note or "", actor(),
                         question.strip()))
        return {"queryId": qid, "returned": len(paths), "useful": len(set(norm)), "relevant": sorted(set(norm))}
    finally:
        con.close()


def record_read(cfg: dict, path: str, section=None, query_id: str = "") -> dict | None:
    """Implicit feedback: an agent that reads a note a query returned found that result worth opening.
    The read is tied to `query_id` when given (`read --query-id`), else to the same session's latest query
    that returned the note within READ_WINDOW_MIN minutes. Weaker evidence than `feedback --useful`
    (opening is not relying), so it is kept apart and reported as `implicit` in stats. Never raises."""
    if not enabled() or not path:
        return None
    try:
        sess = session_id()
        con = _open(cfg)
        try:
            row, how = None, ""
            if query_id:
                row = con.execute("SELECT query_id, rank, role FROM query_results WHERE query_id = ? AND path = ?",
                                  (query_id, path)).fetchone()
                how = "explicit" if row else ""
            if row is None and sess:
                since = (dt.datetime.now() - dt.timedelta(minutes=READ_WINDOW_MIN)).isoformat(timespec="seconds")
                row = con.execute("""SELECT r.query_id, r.rank, r.role FROM query_results r JOIN queries q ON q.id = r.query_id
                                     WHERE q.session = ? AND q.ts >= ? AND r.path = ? ORDER BY q.ts DESC LIMIT 1""",
                                  (sess, since, path)).fetchone()
                how = "session" if row else ""
            with con:
                con.execute("INSERT INTO reads (ts, session, path, section, query_id, rank, role, how, actor) "
                            "VALUES (?,?,?,?,?,?,?,?,?)",
                            (dt.datetime.now().isoformat(timespec="seconds"), sess, path,
                             section if isinstance(section, str) else None,
                             row["query_id"] if row else None, row["rank"] if row else None,
                             row["role"] if row else None, how, actor()))
            return {"queryId": row["query_id"], "rank": row["rank"], "how": how} if row else None
        finally:
            con.close()
    except Exception:
        return None


def _implicit(con, col: str, since: str, real_q: str) -> dict:
    """Read-through per group: of the queries that carry a session (so a read can be tied to them),
    how many had a returned note read, whether the top match was, and the best rank read."""
    rows = con.execute(f"""
      SELECT {col} AS grp, COUNT(*) AS queries,
             SUM(CASE WHEN EXISTS (SELECT 1 FROM reads x WHERE x.query_id = q.id) THEN 1 ELSE 0 END) AS read_any,
             SUM(CASE WHEN EXISTS (SELECT 1 FROM reads x WHERE x.query_id = q.id AND x.rank = 1 AND x.role = 'match')
                 THEN 1 ELSE 0 END) AS top1_read
      FROM queries q WHERE q.ts >= ? AND q.session != ''{real_q} GROUP BY grp ORDER BY queries DESC""",
                       (since,)).fetchall()
    groups = []
    for r in rows:
        g = dict(r)
        g["read_rate"] = round(g["read_any"] / g["queries"], 3) if g["queries"] else None
        g["top1_read_rate"] = round(g["top1_read"] / g["queries"], 3) if g["queries"] else None
        groups.append(g)
    unattributed = con.execute("SELECT COUNT(*) FROM reads WHERE ts >= ? AND query_id IS NULL", (since,)).fetchone()[0]
    return {"note": "reads of returned notes (opening, not relying): weaker than feedback --useful",
            "groups": groups, "reads_without_query": unattributed}


def stats(cfg: dict, days: int = 7, by: str = "retrieval", include_tests: bool = False) -> dict:
    """Precision from feedback (latest report per query): useful / returned, overall and grouped."""
    col = {"retrieval": "q.retrieval", "command": "q.command", "keyword": "q.keyword", "store": "q.store",
           "ranking": "q.ranking", "match_mode": "q.match_mode", "day": "substr(q.ts, 1, 10)"}.get(by, "q.retrieval")
    since = (dt.datetime.now() - dt.timedelta(days=days)).isoformat(timespec="seconds")
    con = _open(cfg)
    try:
        real = "" if include_tests else f" AND {_not_test()}"
        real_q = "" if include_tests else f" AND {_not_test('q')}"
        total = con.execute(f"SELECT COUNT(*) FROM queries WHERE ts >= ?{real}", (since,)).fetchone()[0]
        rows = con.execute(f"""
          WITH latest AS (SELECT f.* FROM feedback f WHERE f.id = (SELECT MAX(id) FROM feedback g WHERE g.query_id = f.query_id))
          SELECT {col} AS grp, COUNT(*) AS queries, SUM(l.returned) AS returned, SUM(l.useful_count) AS useful,
                 SUM(CASE WHEN l.useful_count = 0 THEN 1 ELSE 0 END) AS none_useful,
                 SUM(CASE WHEN EXISTS (SELECT 1 FROM query_results r WHERE r.query_id = q.id AND r.role = 'match'
                          AND r.rank = 1 AND l.useful LIKE '%"' || r.path || '"%') THEN 1 ELSE 0 END) AS top1_useful
          FROM latest l JOIN queries q ON q.id = l.query_id WHERE q.ts >= ?{real_q} GROUP BY grp ORDER BY queries DESC""",
                           (since,)).fetchall()
        groups = []
        for r in rows:
            g = dict(r)
            g["precision"] = round(g["useful"] / g["returned"], 3) if g["returned"] else None
            g["answered"] = round(1 - g["none_useful"] / g["queries"], 3) if g["queries"] else None
            g["top1_useful_rate"] = round(g["top1_useful"] / g["queries"], 3) if g["queries"] else None
            if g["queries"] < 5:
                g["note"] = "fewer than five queries with feedback: indicative only"
            groups.append(g)
        with_fb = sum(g["queries"] for g in groups)
        out = {"days": days, "by": by, "queries": total, "with_feedback": with_fb,
               "feedback_rate": round(with_fb / total, 3) if total else None, "groups": groups, "log": log_path(cfg),
               "implicit": _implicit(con, col, since, real_q)}
        if not include_tests:
            out["tests_excluded"] = con.execute(f"SELECT COUNT(*) FROM queries WHERE ts >= ? AND NOT ({_not_test()})",
                                                (since,)).fetchone()[0]
        return out
    finally:
        con.close()


def recent(cfg: dict, limit: int = 50, days: int = 7, include_tests: bool = False) -> dict:
    """The latest transactions with their feedback, for review tools (the Vault Analysis app)."""
    since = (dt.datetime.now() - dt.timedelta(days=days)).isoformat(timespec="seconds")
    con = _open(cfg)
    try:
        real = "" if include_tests else f" AND {_not_test()}"
        qs = [dict(r) for r in con.execute(f"SELECT * FROM queries WHERE ts >= ?{real} ORDER BY ts DESC LIMIT ?",
                                           (since, limit))]
        for q in qs:
            q["results"] = [dict(r) for r in con.execute(
                "SELECT rank, path, role, section, score, similarity FROM query_results WHERE query_id = ? ORDER BY rank", (q["id"],))]
            fb = con.execute("SELECT ts, question, useful, useful_count, none, note FROM feedback WHERE query_id = ? ORDER BY id DESC LIMIT 1",
                             (q["id"],)).fetchone()
            q["feedback"] = dict(fb) if fb else None
            q["reads"] = [dict(r) for r in con.execute(
                "SELECT ts, path, section, rank, role, how FROM reads WHERE query_id = ? ORDER BY id", (q["id"],))]
        return {"count": len(qs), "queries": qs}
    finally:
        con.close()
