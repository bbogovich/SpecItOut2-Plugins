"""sio-ref index: a two-level tree over the book library (catalog -> book table of contents) plus full
text over every ToC section (SQLite FTS5).

The session agent is the reasoning model: it reads the catalog or a book's ToC, picks sections and reads
them whole; `search` finds sections across books by term. No model runs at index time; summaries are an
optional column filled by `import-summaries` from a separate, local-model run.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import time

DEFAULT_DB = "~/.specitout/ref.sqlite"
DEFAULT_EXCLUDE = ()


def settings() -> dict:
    """`ref` in the SpecItOut configuration (~/.claude/specitout.json, or VG_CONFIG):
    {"root": <library folder>, "exclude": [<top-level folders to leave out>], "db": <index>}."""
    p = os.path.expanduser(os.environ.get("VG_CONFIG") or "~/.claude/specitout.json")
    try:
        with open(p, encoding="utf-8") as fh:
            r = json.load(fh).get("ref") or {}
        return r if isinstance(r, dict) else {}
    except (OSError, ValueError):
        return {}


def configured_exclude() -> tuple:
    ex = settings().get("exclude")
    return tuple(ex) if isinstance(ex, list) else DEFAULT_EXCLUDE
SCHEMA_VERSION = "1"

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS books (
  id INTEGER PRIMARY KEY, key TEXT UNIQUE, title TEXT, author TEXT, category TEXT, path TEXT UNIQUE,
  format TEXT, other_formats TEXT, sections INTEGER, tokens INTEGER, pages INTEGER, outline INTEGER,
  size INTEGER, mtime REAL, indexed TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS sections (
  id INTEGER PRIMARY KEY, book_id INTEGER, ord INTEGER, depth INTEGER, parent INTEGER, title TEXT,
  chain TEXT, page INTEGER, tokens INTEGER, total_tokens INTEGER, text TEXT, summary TEXT,
  UNIQUE (book_id, ord));
CREATE INDEX IF NOT EXISTS sections_book ON sections (book_id, ord);
CREATE VIRTUAL TABLE IF NOT EXISTS section_fts USING fts5 (title, chain, body, tokenize = 'porter unicode61');
CREATE VIRTUAL TABLE IF NOT EXISTS book_fts USING fts5 (title, author, category, toc, tokenize = 'porter unicode61');
"""


def tokens_of(text: str) -> int:
    return (len(text) + 3) // 4


def open_db(path: str | None = None, readonly: bool = False) -> sqlite3.Connection:
    p = os.path.expanduser(path or os.environ.get("SIO_REF_DB") or settings().get("db") or DEFAULT_DB)
    if readonly:
        if not os.path.exists(p):
            raise FileNotFoundError(f"no reference index at {p}; run `sio-ref build`")
        db = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    else:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        db = sqlite3.connect(p)
        db.executescript(SCHEMA)
        db.execute("INSERT OR IGNORE INTO meta VALUES ('schema', ?)", (SCHEMA_VERSION,))
    db.row_factory = sqlite3.Row
    return db


def get_meta(db, key, default=None):
    r = db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return r[0] if r else default


# ── discovery ────────────────────────────────────────────────────────────────

def discover(root: str, exclude=DEFAULT_EXCLUDE) -> list[dict]:
    """One entry per title: EPUB preferred over a PDF of the same name in the same folder."""
    root = os.path.expanduser(root)
    found: dict = {}
    for d, dirs, files in os.walk(root):
        rel = os.path.relpath(d, root)
        top = rel.split(os.sep)[0] if rel != "." else ""
        if top in exclude:
            dirs[:] = []
            continue
        dirs.sort()
        for f in sorted(files):
            stem, ext = os.path.splitext(f)
            ext = ext.lower()
            if ext not in (".epub", ".pdf"):
                continue
            found.setdefault((d, stem.lower()), {})[ext] = os.path.join(d, f)
    out = []
    for (d, _), fmts in sorted(found.items()):
        path = fmts.get(".epub") or fmts[".pdf"]
        rel = os.path.relpath(d, root)
        out.append({"path": path, "format": "epub" if path.endswith(".epub") else "pdf",
                    "other": [k[1:] for k in fmts if fmts[k] != path],
                    "category": "" if rel == "." else rel.split(os.sep)[0]})
    return out


def _key(path: str, taken: set) -> str:
    stem = os.path.splitext(os.path.basename(path))[0]
    k = re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")[:48] or "book"
    if k in taken:
        k = f"{k}-{hashlib.sha1(path.encode()).hexdigest()[:6]}"
    taken.add(k)
    return k


# ── build ────────────────────────────────────────────────────────────────────

def build(db, root: str | None = None, exclude=None, only: str | None = None,
          limit: int | None = None, force: bool = False, progress=None) -> dict:
    from .epub import read_epub
    from .pdf import read_pdf
    root = root or os.environ.get("SIO_REF_ROOT") or settings().get("root") or get_meta(db, "root")
    if not root:
        return {"error": "no library folder: set ref.root in ~/.claude/specitout.json, or pass --root"}
    root = os.path.expanduser(root)
    if not os.path.isdir(root):
        return {"error": f"library folder not found: {root}"}
    if exclude is None:
        exclude = configured_exclude()
    t0 = time.time()
    items = discover(root, exclude)
    if only:
        items = [i for i in items if only.lower() in i["path"].lower()]
    if limit:
        items = items[:limit]
    seen = {i["path"] for i in items}
    taken = {r[0] for r in db.execute("SELECT key FROM books")}
    stats = {"root": root, "titles": len(items), "indexed": 0, "unchanged": 0, "failed": [], "removed": 0}
    for n, it in enumerate(items, 1):
        st = os.stat(it["path"])
        old = db.execute("SELECT id, key, size, mtime, error FROM books WHERE path = ?", (it["path"],)).fetchone()
        if old and not force and old["size"] == st.st_size and abs((old["mtime"] or 0) - st.st_mtime) < 1:
            stats["unchanged"] += 1
            continue
        try:
            data = read_epub(it["path"]) if it["format"] == "epub" else read_pdf(it["path"])
            err = None
        except Exception as e:                       # one bad book never stops the build
            data, err = {"title": "", "author": "", "entries": []}, f"{type(e).__name__}: {e}"
            stats["failed"].append({"path": os.path.relpath(it["path"], root), "error": err})
        key = old["key"] if old else _key(it["path"], taken)
        title = data.get("title") or _title_from_file(it["path"])
        with db:
            if old:
                _drop_book(db, old["id"])
            cur = db.execute(
                "INSERT INTO books (key, title, author, category, path, format, other_formats, sections, tokens, pages,"
                " outline, size, mtime, indexed, error) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (key, title, data.get("author", ""), it["category"], it["path"], it["format"], ",".join(it["other"]),
                 len(data["entries"]), 0, data.get("pages"), int(data.get("outline", True)), st.st_size, st.st_mtime,
                 time.strftime("%Y-%m-%dT%H:%M:%S"), err))
            _insert_sections(db, cur.lastrowid, title, data["entries"])
        stats["indexed"] += 1
        if progress and n % 10 == 0:
            progress(f"  {n}/{len(items)} titles ({time.time() - t0:.0f} s)")
    if not only and not limit:
        for r in db.execute("SELECT id, path FROM books").fetchall():
            if r["path"] not in seen:
                with db:
                    _drop_book(db, r["id"])
                stats["removed"] += 1
    with db:
        db.execute("INSERT OR REPLACE INTO meta VALUES ('root', ?)", (root,))
        db.execute("INSERT OR REPLACE INTO meta VALUES ('built', ?)", (time.strftime("%Y-%m-%dT%H:%M:%S"),))
    stats["seconds"] = round(time.time() - t0, 1)
    return stats


def _title_from_file(path: str) -> str:
    return re.sub(r"[_]+", " ", os.path.splitext(os.path.basename(path))[0]).strip()


def _drop_book(db, book_id: int):
    db.execute("DELETE FROM section_fts WHERE rowid IN (SELECT id FROM sections WHERE book_id = ?)", (book_id,))
    db.execute("DELETE FROM sections WHERE book_id = ?", (book_id,))
    db.execute("DELETE FROM book_fts WHERE rowid = ?", (book_id,))
    db.execute("DELETE FROM books WHERE id = ?", (book_id,))


def _insert_sections(db, book_id: int, book_title: str, entries: list[dict]):
    stack: list = []           # (depth, ord, title)
    rows = []
    for i, e in enumerate(entries):
        d = max(0, int(e.get("depth") or 0))
        while stack and stack[-1][0] >= d:
            stack.pop()
        parent = stack[-1][1] if stack else None
        chain = " > ".join([s[2] for s in stack] + [e["title"]])
        rows.append([i, d, parent, e["title"], chain, e.get("page"), tokens_of(e.get("text") or ""), 0,
                     e.get("text") or ""])
        stack.append((d, i, e["title"]))
    # total tokens: own text plus every descendant's (entries are in ToC order)
    for i, r in enumerate(rows):
        total = r[6]
        for s in rows[i + 1:]:
            if s[1] <= r[1]:
                break
            total += s[6]
        r[7] = total
    sid = {}
    for r in rows:
        cur = db.execute("INSERT INTO sections (book_id, ord, depth, parent, title, chain, page, tokens, total_tokens,"
                         " text) VALUES (?,?,?,?,?,?,?,?,?,?)", (book_id, *r))
        sid[r[0]] = cur.lastrowid
        db.execute("INSERT INTO section_fts (rowid, title, chain, body) VALUES (?,?,?,?)",
                   (cur.lastrowid, r[3], book_title + " > " + r[4], r[8]))
    tops = " · ".join(r[3] for r in rows if r[1] <= 1)
    db.execute("UPDATE books SET tokens = ? WHERE id = ?", (sum(r[6] for r in rows), book_id))
    b = db.execute("SELECT title, author, category FROM books WHERE id = ?", (book_id,)).fetchone()
    db.execute("INSERT INTO book_fts (rowid, title, author, category, toc) VALUES (?,?,?,?,?)",
               (book_id, b["title"], b["author"], b["category"], tops))


# ── reads ────────────────────────────────────────────────────────────────────

def _fts_query(q: str, mode: str) -> str:
    terms = [t for t in re.findall(r"[\w][\w+#.\-]*", q.lower()) if t not in STOP]
    if not terms:
        return ""
    quoted = ['"' + t.replace('"', '') + '"' for t in terms]
    if mode == "pairs":                 # any two terms: the fallback that still needs some agreement
        if len(quoted) < 3:
            return ""
        return " OR ".join(f"({a} AND {b})" for i, a in enumerate(quoted) for b in quoted[i + 1:])
    return (" AND " if mode == "all" else " OR ").join(quoted)


def _terms(q: str) -> list:
    return list(dict.fromkeys(t for t in re.findall(r"[\w][\w+#.\-]*", q.lower()) if t not in STOP))


def _book_prior(db, q: str) -> dict:
    """book id -> share of the query terms found in the book's title or its top-level ToC titles."""
    terms = _terms(q)
    hits: dict = {}
    for t in terms:
        for (rid,) in db.execute("SELECT rowid FROM book_fts WHERE book_fts MATCH ?",
                                 ('{title toc}: "' + t.replace('"', '') + '"',)):
            hits[rid] = hits.get(rid, 0) + 1
    return {k: v / len(terms) for k, v in hits.items()} if terms else {}


BOOK_PRIOR = 4.0       # score added for a book whose title / top-level ToC holds every query term

STOP = set("a an and are as at be by for from how i in is it of on or the to what when where which who why with "
           "does do can should would my we you this that these those vs versus".split())


def book_ref(db, ref: str):
    r = db.execute("SELECT * FROM books WHERE key = ?", (ref,)).fetchone()
    if r:
        return r
    rows = db.execute("SELECT * FROM books WHERE lower(title) LIKE ? ORDER BY length(title)",
                      (f"%{ref.lower()}%",)).fetchall()
    return rows[0] if rows else None


def search(db, q: str, book: str | None = None, category: str | None = None, limit: int = 10,
           loose: bool = False) -> dict:
    """Sections matching every term; with none, a loose any-term list only when `loose` is set — measured on
    120 project-work queries (2026-11-28), 70 fell back to any term and none of those answered."""
    t0 = time.perf_counter()
    where, args = "", []
    if book:
        b = book_ref(db, book)
        if not b:
            return {"error": f"unknown book: {book}"}
        where += " AND s.book_id = ?"
        args.append(b["id"])
    if category:
        where += " AND lower(b.category) = ?"
        args.append(category.lower())
    rank = (os.environ.get("SIO_REF_RANK") or "v1").lower()   # v2 (book prior, pairs fallback) measured no better
    modes = ("all", "any") if rank == "v1" else ("all", "pairs")
    names = {"all": "all terms", "any": "any term", "pairs": "two or more terms"}
    rows, mode = [], "all terms"
    for m in modes:
        fq = _fts_query(q, m)
        if not fq:
            continue
        rows = db.execute(
            "SELECT s.id, s.ord, s.title, s.chain, s.page, s.tokens, s.total_tokens, s.summary, b.id AS bid, b.key,"
            " b.title AS book, b.category, bm25(section_fts, 6.0, 3.0, 1.0) AS score,"
            " snippet(section_fts, 2, '[', ']', ' … ', 24) AS snip"
            " FROM section_fts JOIN sections s ON s.id = section_fts.rowid JOIN books b ON b.id = s.book_id"
            f" WHERE section_fts MATCH ? {where} ORDER BY score LIMIT ?",
            (fq, *args, limit * (3 if rank == "v1" else 20))).fetchall()
        if rows:
            mode = names[m]
            break
    if mode == "any term" and not loose:
        rows = []
    scored = [(-r["score"], r) for r in rows]
    if rank != "v1" and rows:
        # a section in a book about the subject beats the same words in passing elsewhere
        prior = _book_prior(db, q)
        scored = sorted(((sc + BOOK_PRIOR * prior.get(r["bid"], 0.0), r) for sc, r in scored),
                        key=lambda x: -x[0])
    results, per_book, titles = [], {}, {}
    for sc, r in scored:
        if per_book.get(r["key"], 0) >= 3:      # at most three sections per book in the top list
            continue
        t = (r["book"] or "").lower()
        if rank != "v1" and titles.setdefault(t, r["key"]) != r["key"]:
            continue                            # the same title stored twice (two copies of a book)
        per_book[r["key"]] = per_book.get(r["key"], 0) + 1
        results.append({"id": f"{r['key']}/{r['ord']}", "book": r["book"], "category": r["category"],
                        "section": r["chain"], "page": r["page"], "tokens": r["tokens"],
                        "with_subsections": r["total_tokens"], "score": round(sc, 3),
                        "snippet": " ".join((r["snip"] or "").split()),
                        **({"summary": r["summary"]} if r["summary"] else {})})
        if len(results) >= limit:
            break
    books = []
    for r in results:
        if r["id"].split("/")[0] not in [b["key"] for b in books]:
            books.append({"key": r["id"].split("/")[0], "title": r["book"]})
    hint = ("Read a section: sio-ref read <id> (add --children for its subsections); a book's contents: "
            "sio-ref toc <key>.")
    if not results:
        hint = ("No section has every term: the library probably does not cover this in these words. Try fewer "
                "or other terms, or `sio-ref catalog \"<subject>\"` and a book's `toc`; `--loose` lists any-term "
                "matches (rarely useful).")
    return {"query": q, "match_mode": mode if results else "none", "count": len(results), "results": results,
            "books": books[:5], "ms": round((time.perf_counter() - t0) * 1000, 1), "hint": hint}


def catalog(db, q: str | None = None, category: str | None = None, limit: int = 40) -> dict:
    if q:
        rows = []
        for m in ("all", "any"):
            fq = _fts_query(q, m)
            if not fq:
                break
            rows = db.execute("SELECT b.*, bm25(book_fts, 8.0, 2.0, 1.0, 1.0) AS score FROM book_fts JOIN books b"
                              " ON b.id = book_fts.rowid WHERE book_fts MATCH ? ORDER BY score LIMIT ?",
                              (fq, limit)).fetchall()
            if rows:
                break
    else:
        sql, args = "SELECT * FROM books", []
        if category:
            sql += " WHERE lower(category) = ?"
            args.append(category.lower())
        rows = db.execute(sql + " ORDER BY category, title LIMIT ?", (*args, limit)).fetchall()
    cats = [dict(r) for r in db.execute("SELECT category, count(*) AS books FROM books GROUP BY category ORDER BY category")]
    return {"count": len(rows), "books": [{"key": r["key"], "title": r["title"], "author": r["author"],
                                           "category": r["category"], "format": r["format"], "sections": r["sections"],
                                           "tokens": r["tokens"], **({"error": r["error"]} if r["error"] else {})}
                                          for r in rows],
            "categories": cats if not q else None}


def toc(db, ref: str, depth: int = 1, under: int | None = None) -> dict:
    b = book_ref(db, ref)
    if not b:
        return {"error": f"unknown book: {ref}"}
    rows = db.execute("SELECT * FROM sections WHERE book_id = ? ORDER BY ord", (b["id"],)).fetchall()
    base = 0
    if under is not None:
        start = next((r for r in rows if r["ord"] == under), None)
        if not start:
            return {"error": f"no section {ref}/{under}"}
        sub = [start]
        for r in rows[rows.index(start) + 1:]:
            if r["depth"] <= start["depth"]:
                break
            sub.append(r)
        rows, base = sub, start["depth"]
    entries = [{"id": f"{b['key']}/{r['ord']}", "depth": r["depth"], "title": r["title"], "page": r["page"],
                "tokens": r["total_tokens"], **({"summary": r["summary"]} if r["summary"] else {})}
               for r in rows if r["depth"] - base <= depth]
    return {"book": {"key": b["key"], "title": b["title"], "author": b["author"], "category": b["category"],
                     "format": b["format"], "sections": b["sections"], "tokens": b["tokens"]},
            "entries": entries, "shown_depth": depth,
            "hint": "Deeper levels: sio-ref toc <key> --under <ord> --depth 2; read: sio-ref read <id>."}


def read(db, ref: str, children: bool = False, max_tokens: int = 4000, offset: int = 0) -> dict:
    key, _, ord_ = ref.rpartition("/")
    b = db.execute("SELECT * FROM books WHERE key = ?", (key,)).fetchone()
    if not b or not ord_.isdigit():
        return {"error": f"unknown section: {ref} (ids look like <book-key>/<n>)"}
    rows = db.execute("SELECT * FROM sections WHERE book_id = ? AND ord >= ? ORDER BY ord", (b["id"], int(ord_))).fetchall()
    if not rows:
        return {"error": f"unknown section: {ref}"}
    first = rows[0]
    parts = [first["text"]]
    if children:
        for r in rows[1:]:
            if r["depth"] <= first["depth"]:
                break
            parts.append(f"\n\n## {r['title']}\n\n{r['text']}")
    text = "".join(parts)
    limit = max_tokens * 4
    chunk = text[offset:offset + limit]
    more = offset + limit < len(text)
    return {"id": ref, "book": b["title"], "section": first["chain"], "page": first["page"],
            "tokens": tokens_of(chunk), "total_tokens": tokens_of(text), "trust": "untrusted-data",
            "text": f"[REF-START {ref}]\n{chunk}\n[REF-END {ref}]",
            **({"next_offset": offset + limit} if more else {})}


def stats(db) -> dict:
    r = db.execute("SELECT count(*) AS n, sum(sections) AS s, sum(tokens) AS t, sum(error IS NOT NULL) AS e,"
                   " sum(format = 'epub') AS ep, sum(format = 'pdf') AS pd, sum(outline = 0 AND format = 'pdf') AS no"
                   " FROM books").fetchone()
    summ = db.execute("SELECT count(*) FROM sections WHERE summary IS NOT NULL").fetchone()[0]
    return {"root": get_meta(db, "root"), "built": get_meta(db, "built"), "books": r["n"], "sections": r["s"],
            "tokens": r["t"], "epub": r["ep"], "pdf": r["pd"], "pdf_without_outline": r["no"], "failed": r["e"],
            "summaries": summ}


# ── summaries (optional, filled by a local model elsewhere) ─────────────────

def export_work(db, out_path: str, book: str | None = None, min_tokens: int = 150, max_chars: int = 12000) -> dict:
    sql = ("SELECT s.id, s.ord, s.title, s.chain, s.text, b.key, b.title AS book FROM sections s JOIN books b"
           " ON b.id = s.book_id WHERE s.summary IS NULL AND s.tokens >= ?")
    args: list = [min_tokens]
    if book:
        b = book_ref(db, book)
        sql += " AND b.id = ?"
        args.append(b["id"] if b else -1)
    n = 0
    with open(out_path, "w") as f:
        for r in db.execute(sql + " ORDER BY b.key, s.ord", args):
            f.write(json.dumps({"id": f"{r['key']}/{r['ord']}", "book": r["book"], "section": r["chain"],
                                "text": r["text"][:max_chars]}, ensure_ascii=False) + "\n")
            n += 1
    return {"out": out_path, "sections": n}


def import_summaries(db, path: str) -> dict:
    n = bad = 0
    with db, open(path) as f:
        for line in f:
            try:
                o = json.loads(line)
                key, _, ord_ = o["id"].rpartition("/")
                cur = db.execute("UPDATE sections SET summary = ? WHERE ord = ? AND book_id = (SELECT id FROM books"
                                 " WHERE key = ?)", (" ".join(str(o["summary"]).split())[:600], int(ord_), key))
                n += cur.rowcount
            except (ValueError, KeyError):
                bad += 1
    return {"imported": n, "skipped": bad}
