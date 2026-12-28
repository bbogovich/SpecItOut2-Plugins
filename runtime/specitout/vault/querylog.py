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
import re
import secrets
import sqlite3
from pathlib import Path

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
CREATE TABLE IF NOT EXISTS captures (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, session TEXT NOT NULL DEFAULT '', command TEXT NOT NULL,
  path TEXT NOT NULL, actor TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS idx_captures_session ON captures(session, ts);
"""

# VP-20: a none-useful query followed, in the same session and within this window, by a capture is a correct
# absence ("is X already recorded?" → no → captured), not a retrieval miss.
CAPTURE_WINDOW_MIN = 120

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


# Backend-comparison and benchmark runs replay real queries (run_eval.py replay runs as agent:compare);
# they are not use, so curation and the baseline set leave them out (#34).
COMPARE_PREFIXES = ("agent:compare", "bench")


def is_compare_actor(value) -> bool:
    return str(value or "").lower().startswith(COMPARE_PREFIXES)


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
    con.create_function("about", 2, _about, deterministic=True)
    con.execute("PRAGMA journal_mode = WAL")
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    cols = {r["name"] for r in con.execute("PRAGMA table_info(queries)")}
    if "error" not in cols:
        con.execute("ALTER TABLE queries ADD COLUMN error TEXT NOT NULL DEFAULT ''")
    fcols = {r["name"] for r in con.execute("PRAGMA table_info(feedback)")}
    if "absent" not in fcols:
        con.execute("ALTER TABLE feedback ADD COLUMN absent INTEGER NOT NULL DEFAULT 0")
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


# VP-16: a yes/no about the query ("Did the vault help …?") is not the need; relevance cannot be judged against it.
_YES_NO = re.compile(r"\A\s*(?:did|does|do|was|were|is|are|has|have|could|can)\s+(?:the|this|that|these|those|it|"
                     r"vault|anything|any|results?|search|query|notes?)\b", re.I)
_ABOUT_RESULTS = re.compile(r"\b(?:help(?:ed|ful)?|useful|relevant|surfaced?|results?|returned)\b", re.I)
QUESTION_EXAMPLE = ('e.g. --question "How do I stop key presses being dropped in a fixed-timestep game loop?" — '
                    "the need in your own words, not whether the query helped")


def _words(text: str) -> set:
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def check_question(question: str, query: str) -> str | None:
    """Why a feedback question cannot be judged against (None when it can)."""
    q = (question or "").strip()
    if _YES_NO.match(q) and _ABOUT_RESULTS.search(q):
        return "the question asks whether the results helped; state what you were trying to find out"
    qw, tw = _words(q), _words(query)
    if qw and tw and qw <= tw:
        return "the question only restates the query terms; state the need behind them"
    return None


def feedback(cfg: dict, qid: str, useful: list, none: bool, note: str = "", question: str = "",
             absent: bool = False) -> dict:
    """R-VAULT-041, against the log tables: the id must exist; useful notes must be among its results.
    `question` is what the agent was actually trying to answer — the query is only how it searched — so a
    later analysis can judge relevance itself instead of trusting the count."""
    if not qid:
        raise FeedbackError("feedback needs a queryId (printed by every query as `queryId`)")
    if not (question or "").strip():
        raise FeedbackError("feedback needs --question \"<what you were trying to answer>\" — the analysis "
                            "judges relevance against it")
    none = none or absent
    if bool(useful) == bool(none):
        raise FeedbackError("give --useful <note> (one or more), --none or --absent, not both and not neither")
    con = _open(cfg)
    try:
        q = con.execute("SELECT id, query FROM queries WHERE id = ?", (qid,)).fetchone()
        if not q:
            raise FeedbackError(f"no logged query {qid} (logging off, or older than the log)")
        why = check_question(question, q["query"])
        if why:
            raise FeedbackError(f"--question cannot be judged against: {why}; {QUESTION_EXAMPLE}")
        paths = {r["path"] for r in con.execute("SELECT path FROM query_results WHERE query_id = ?", (qid,))}
        norm = []
        for u in useful:
            u = u if u.endswith(".md") else u + ".md"
            hit = u if u in paths else next((p for p in paths if p.endswith("/" + u) or p == u), None)
            if not hit:
                raise FeedbackError(f"{u} is not among the results of {qid}")
            norm.append(hit)
        with con:
            con.execute("INSERT INTO feedback (query_id, ts, returned, useful, useful_count, none, note, actor, question, "
                        "absent) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (qid, dt.datetime.now().isoformat(timespec="seconds"), len(paths), json.dumps(sorted(set(norm))),
                         len(set(norm)), 1 if none else 0, note or "", actor(),
                         question.strip(), 1 if absent else 0))
        out = {"queryId": qid, "returned": len(paths), "useful": len(set(norm)), "relevant": sorted(set(norm))}
        if absent:
            out["absent"] = True
        return out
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


def record_capture(cfg: dict, command: str, path: str) -> None:
    """VP-20: a note written in this session, so the session's preceding none-useful lookups count as correct
    absences. Never raises."""
    if not enabled() or not path:
        return
    try:
        con = _open(cfg)
        with con:
            con.execute("INSERT INTO captures (ts, session, command, path, actor) VALUES (?,?,?,?,?)",
                        (dt.datetime.now().isoformat(timespec="seconds"), session_id(), command, path, actor()))
        con.close()
    except Exception:
        pass


def backfill_captures(cfg: dict) -> dict:
    """VP-20: captures written before the captures table existed, from the daily telemetry logs' note_created
    events (UTC timestamps, converted to the query log's local time). Idempotent."""
    log_dir = (cfg.get("logs") or {}).get("dir")
    added = seen = 0
    if not log_dir or not os.path.isdir(log_dir):
        return {"added": 0, "events": 0, "logs": log_dir}
    con = _open(cfg)
    try:
        have = {(r["session"], r["path"], r["ts"]) for r in con.execute("SELECT session, path, ts FROM captures")}
        rows = []
        for name in sorted(os.listdir(log_dir)):
            if not re.match(r"vault-\d{4}-\d{2}-\d{2}\.jsonl\Z", name):
                continue
            with open(os.path.join(log_dir, name), encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    try:
                        e = json.loads(line)
                    except ValueError:
                        continue
                    if not isinstance(e, dict) or e.get("event") != "note_created" or e.get("command") == "log":
                        continue
                    seen += 1
                    try:
                        ts = (dt.datetime.fromisoformat(str(e["ts"]).replace("Z", "+00:00")).astimezone()
                              .replace(tzinfo=None).isoformat(timespec="seconds"))
                    except (KeyError, ValueError):
                        continue
                    key = (e.get("sessionId") or "", e.get("path") or "", ts)
                    if key[1] and key not in have:
                        have.add(key)
                        rows.append((ts, key[0], e.get("command") or "", key[1], e.get("actor") or ""))
        with con:
            con.executemany("INSERT INTO captures (ts, session, command, path, actor) VALUES (?,?,?,?,?)", rows)
        added = len(rows)
    finally:
        con.close()
    return {"added": added, "events": seen, "logs": log_dir}


# A none-useful report is a correct absence when the agent said so (--absent) or when the same session captured
# a note within CAPTURE_WINDOW_MIN minutes after the query (VP-20).
_ABSENT_SQL = ("(l.absent = 1 OR (q.session != '' AND EXISTS (SELECT 1 FROM captures c WHERE c.session = q.session "
               "AND c.ts >= q.ts AND c.ts <= strftime('%Y-%m-%dT%H:%M:%S', q.ts, "
               f"'+{CAPTURE_WINDOW_MIN} minutes') AND about(q.query, c.path))))")

_SHORT = frozenset("the and for with from into what how why does did was are not via use using when where which "
                   "this that recorded already".split())


def _about(query, path) -> int:
    """A capture answers the query it follows when its file name shares a distinctive word with the query."""
    qw = {w for w in _words(query) if len(w) >= 3 and w not in _SHORT}
    pw = set(re.findall(r"[a-z0-9]+", (path or "").rsplit("/", 1)[-1].lower()))
    return 1 if qw & pw else 0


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


# The project scope a query ran in (`--project`, logged in its arguments): one string, a comma list or a JSON
# array; grouped as the ids joined by commas, unscoped queries under "" (#34).
_PROJECT_SQL = ("(CASE WHEN json_valid(q.args) AND json_type(q.args, '$.project') = 'array' "
                "THEN (SELECT group_concat(value, ',') FROM json_each(q.args, '$.project')) "
                "WHEN json_valid(q.args) THEN COALESCE(json_extract(q.args, '$.project'), '') ELSE '' END)")


def project_scope(args) -> list:
    """The ids given to `--project` for one logged query, [] when unscoped."""
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            return []
    value = args.get("project") if isinstance(args, dict) else None
    items = value if isinstance(value, list) else [value] if value else []
    return [p.strip() for x in items for p in str(x).split(",") if p.strip()]


def stats(cfg: dict, days: int = 7, by: str = "retrieval", include_tests: bool = False) -> dict:
    """Precision from feedback (latest report per query): useful / returned, overall and grouped."""
    # VP-25: `search` logs no retrieval mode; label each group by mode and command ("text (search)").
    retrieval_col = ("(CASE WHEN q.retrieval IN ('', 'full-text') THEN 'text' ELSE q.retrieval END || ' (' || q.command || ')')")
    col = {"retrieval": retrieval_col, "command": "q.command", "keyword": "q.keyword", "store": "q.store",
           "ranking": "q.ranking", "match_mode": "q.match_mode", "day": "substr(q.ts, 1, 10)",
           "project": _PROJECT_SQL}.get(by, retrieval_col)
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
                 SUM(CASE WHEN l.useful_count = 0 AND {_ABSENT_SQL} THEN 1 ELSE 0 END) AS correct_absence,
                 SUM(CASE WHEN EXISTS (SELECT 1 FROM query_results r WHERE r.query_id = q.id AND r.role = 'match'
                          AND r.rank = 1 AND l.useful LIKE '%"' || r.path || '"%') THEN 1 ELSE 0 END) AS top1_useful
          FROM latest l JOIN queries q ON q.id = l.query_id WHERE q.ts >= ?{real_q} GROUP BY grp ORDER BY queries DESC""",
                           (since,)).fetchall()
        groups = []
        for r in rows:
            g = dict(r)
            g["precision"] = round(g["useful"] / g["returned"], 3) if g["returned"] else None
            # VP-20: a correct absence is neither answered nor a miss; `answered` counts only questions the
            # vault could answer. `answered_raw` is the old figure (every none-useful report a miss).
            g["misses"] = g["none_useful"] - g["correct_absence"]
            answerable = g["queries"] - g["correct_absence"]
            g["answered"] = round(1 - g["misses"] / answerable, 3) if answerable else None
            g["answered_raw"] = round(1 - g["none_useful"] / g["queries"], 3) if g["queries"] else None
            g["top1_useful_rate"] = round(g["top1_useful"] / answerable, 3) if answerable else None
            if g["queries"] < 5:
                g["note"] = "fewer than five queries with feedback: indicative only"
            groups.append(g)
        with_fb = sum(g["queries"] for g in groups)
        out = {"days": days, "by": by, "queries": total, "with_feedback": with_fb,
               "feedback_rate": round(with_fb / total, 3) if total else None, "groups": groups, "log": log_path(cfg),
               "implicit": _implicit(con, col, since, real_q),
               "definitions": {"correct_absence": "none useful, and reported --absent or followed by a capture in the "
                                                  f"same session within {CAPTURE_WINDOW_MIN} min whose file name "
                                                  "shares a distinctive word with the query",
                               "answered": "1 - misses / (queries - correct_absence)",
                               "top1_useful_rate": "top-1 useful / (queries - correct_absence)"}}
        if not include_tests:
            out["tests_excluded"] = con.execute(f"SELECT COUNT(*) FROM queries WHERE ts >= ? AND NOT ({_not_test()})",
                                                (since,)).fetchone()[0]
        return out
    finally:
        con.close()


def absent_not_captured(cfg: dict, days: int = 7, limit: int = 15, include_tests: bool = False,
                        include_compare: bool = False) -> dict:
    """R-VAULT-025.C9 (VP-44): the queries whose latest report is `--absent` and that no capture in the same
    session followed within CAPTURE_WINDOW_MIN minutes, newest first: `count` of them all, `queries` the first
    `limit`. Unlike `_ABSENT_SQL`, any capture counts: the note may be named in other words than the query. A
    query logged without a session cannot be tied to a capture and is listed. Opened read-only: a missing log,
    or one from before absences were recorded, is no absences."""
    path = log_path(cfg)
    if not os.path.isfile(path):
        return {"count": 0, "queries": []}
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    con = sqlite3.connect(Path(path).absolute().as_uri() + "?mode=ro", uri=True, timeout=5)
    con.row_factory = sqlite3.Row
    try:
        rows = con.execute(f"""
          SELECT q.id, q.ts, q.query, q.keyword, q.session, q.actor, f.question FROM queries q
          JOIN feedback f ON f.id = (SELECT MAX(id) FROM feedback g WHERE g.query_id = q.id)
          WHERE f.absent = 1 AND q.ts >= ? AND NOT (q.session != '' AND EXISTS (
            SELECT 1 FROM captures c WHERE c.session = q.session AND c.ts >= q.ts
            AND c.ts <= strftime('%Y-%m-%dT%H:%M:%S', q.ts, '+{CAPTURE_WINDOW_MIN} minutes')))
          ORDER BY q.ts DESC, q.id DESC""", (since,)).fetchall()
    except sqlite3.OperationalError:
        return {"count": 0, "queries": []}
    finally:
        con.close()
    rows = [r for r in rows if (include_tests or not is_test_actor(r["actor"]))
            and (include_compare or not is_compare_actor(r["actor"]))]
    return {"count": len(rows),
            "queries": [{"queryId": r["id"], "query": r["query"] + (f" --keyword {r['keyword']}" if r["keyword"] else ""),
                         "question": r["question"], "session": r["session"], "ts": r["ts"]} for r in rows[:limit]]}


def recent(cfg: dict, limit: int = 50, days: int = 7, include_tests: bool = False) -> dict:
    """The latest transactions with their feedback, for review tools (the Vault Analysis app)."""
    since = (dt.datetime.now() - dt.timedelta(days=days)).isoformat(timespec="seconds")
    con = _open(cfg)
    try:
        real = "" if include_tests else f" AND {_not_test()}"
        qs = [dict(r) for r in con.execute(f"SELECT * FROM queries WHERE ts >= ?{real} ORDER BY ts DESC LIMIT ?",
                                           (since, limit))]
        for q in qs:
            q["project"] = project_scope(q.get("args"))
            q["results"] = [dict(r) for r in con.execute(
                "SELECT rank, path, role, section, score, similarity FROM query_results WHERE query_id = ? ORDER BY rank", (q["id"],))]
            fb = con.execute("SELECT ts, question, useful, useful_count, none, absent, note FROM feedback WHERE query_id = ? ORDER BY id DESC LIMIT 1",
                             (q["id"],)).fetchone()
            q["feedback"] = dict(fb) if fb else None
            q["captured_after"] = [r["path"] for r in con.execute(
                "SELECT path FROM captures WHERE session = ? AND session != '' AND ts >= ? AND "
                f"ts <= strftime('%Y-%m-%dT%H:%M:%S', ?, '+{CAPTURE_WINDOW_MIN} minutes') ORDER BY ts",
                (q["session"], q["ts"], q["ts"]))]
            q["reads"] = [dict(r) for r in con.execute(
                "SELECT ts, path, section, rank, role, how FROM reads WHERE query_id = ? ORDER BY id", (q["id"],))]
        return {"count": len(qs), "queries": qs}
    finally:
        con.close()
