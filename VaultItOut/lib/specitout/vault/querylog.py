"""Query transactions and relevance feedback, in database tables that outlive the index (R-VAULT-041).

Every read command gets a transaction id (`queryId`) printed in its output and recorded here with the
query, its options and every returned note. After an agent has used the results it reports which were
relevant: `sio-vault feedback <queryId> --useful <note> … | --none`. Precision is then measured against
what the agent was actually looking for, not guessed from the query text.

The tables live in their own SQLite file (`logDb`, default ~/.specitout/vault-log.sqlite), apart from the
index — whichever store holds the index (SQLite or Postgres) — so a rebuild, a deleted index or a
recreated container never loses them. VG_LOG_ENABLED=0 (evaluation, background polling) records nothing.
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
"""


def log_path(cfg: dict) -> str:
    return os.path.expanduser(cfg.get("logDb") or os.path.join("~", ".specitout", "vault-log.sqlite"))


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
    return con


def new_id() -> str:
    return dt.datetime.now().strftime("q%Y%m%d-%H%M%S-") + secrets.token_hex(3)


def record(cfg: dict, qid: str, command: str, query: str, args: dict, result: dict, duration_ms) -> None:
    """Store one query transaction and its returned notes. Never raises: logging must not fail a query."""
    if not enabled() or not isinstance(result, dict) or "error" in result:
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
                        "ranking, store, returned, best_similarity, weak_match, duration_ms, session, actor) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (qid, dt.datetime.now().isoformat(timespec="seconds"), command, query or "",
                         json.dumps({k: v for k, v in (args or {}).items() if isinstance(v, (str, int, float, bool, list))
                                     and v not in ("", None)}, default=str),
                         ",".join(args.get("keyword") or []) if isinstance(args.get("keyword"), list) else str(args.get("keyword") or ""),
                         ret.get("mode", ""), result.get("match_mode") or "", result.get("ranking") or "",
                         (cfg.get("store") or {}).get("kind", "sqlite"), len(rows), ret.get("best_similarity"),
                         1 if ret.get("weak_match") else 0, duration_ms,
                         os.environ.get("CLAUDE_SESSION_ID") or os.environ.get("SPECITOUT_RUN") or "",
                         os.environ.get("SPECITOUT_ACTOR") or ""))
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
                         len(set(norm)), 1 if none else 0, note or "", os.environ.get("SPECITOUT_ACTOR") or "",
                         question.strip()))
        return {"queryId": qid, "returned": len(paths), "useful": len(set(norm)), "relevant": sorted(set(norm))}
    finally:
        con.close()


def stats(cfg: dict, days: int = 7, by: str = "retrieval") -> dict:
    """Precision from feedback (latest report per query): useful / returned, overall and grouped."""
    col = {"retrieval": "q.retrieval", "command": "q.command", "keyword": "q.keyword", "store": "q.store",
           "ranking": "q.ranking", "match_mode": "q.match_mode", "day": "substr(q.ts, 1, 10)"}.get(by, "q.retrieval")
    since = (dt.datetime.now() - dt.timedelta(days=days)).isoformat(timespec="seconds")
    con = _open(cfg)
    try:
        total = con.execute("SELECT COUNT(*) FROM queries WHERE ts >= ?", (since,)).fetchone()[0]
        rows = con.execute(f"""
          WITH latest AS (SELECT f.* FROM feedback f WHERE f.id = (SELECT MAX(id) FROM feedback g WHERE g.query_id = f.query_id))
          SELECT {col} AS grp, COUNT(*) AS queries, SUM(l.returned) AS returned, SUM(l.useful_count) AS useful,
                 SUM(CASE WHEN l.useful_count = 0 THEN 1 ELSE 0 END) AS none_useful,
                 SUM(CASE WHEN EXISTS (SELECT 1 FROM query_results r WHERE r.query_id = q.id AND r.role = 'match'
                          AND r.rank = 1 AND l.useful LIKE '%"' || r.path || '"%') THEN 1 ELSE 0 END) AS top1_useful
          FROM latest l JOIN queries q ON q.id = l.query_id WHERE q.ts >= ? GROUP BY grp ORDER BY queries DESC""",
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
        return {"days": days, "by": by, "queries": total, "with_feedback": with_fb,
                "feedback_rate": round(with_fb / total, 3) if total else None, "groups": groups, "log": log_path(cfg)}
    finally:
        con.close()


def recent(cfg: dict, limit: int = 50, days: int = 7) -> dict:
    """The latest transactions with their feedback, for review tools (the Vault Analysis app)."""
    since = (dt.datetime.now() - dt.timedelta(days=days)).isoformat(timespec="seconds")
    con = _open(cfg)
    try:
        qs = [dict(r) for r in con.execute("SELECT * FROM queries WHERE ts >= ? ORDER BY ts DESC LIMIT ?", (since, limit))]
        for q in qs:
            q["results"] = [dict(r) for r in con.execute(
                "SELECT rank, path, role, section, score, similarity FROM query_results WHERE query_id = ? ORDER BY rank", (q["id"],))]
            fb = con.execute("SELECT ts, question, useful, useful_count, none, note FROM feedback WHERE query_id = ? ORDER BY id DESC LIMIT 1",
                             (q["id"],)).fetchone()
            q["feedback"] = dict(fb) if fb else None
        return {"count": len(qs), "queries": qs}
    finally:
        con.close()
