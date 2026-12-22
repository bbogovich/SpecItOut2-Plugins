"""Vault → graph indexer.

Incremental by default: a file whose mtime is unchanged is skipped.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys

from .db import open_db, set_meta
from .projects import inventory_ids as load_inventory_ids, note_projects, write_index as write_projects
from .frontmatter import (
    declared_keywords, extract_keywords, extract_tags, extract_wikilinks, keywords_from_tags, parse_note,
    strip_wikilink, utf16_key,
)
from .jscompat import (
    DOT, ML_END, ML_START, S, coalesce, dumps, iso_from_ms, js_str, mtime_ms, now_iso, now_ms,
    trim, truthy,
)
from .semantics import is_hub, DEFAULT_CONFIDENCE, DEFAULT_STATUS, NOTE_TYPES, STATUSES, UNTYPED_REL, UNTYPED_WEIGHT, rel_weight


PROJECT_IDS_META = "projectsFromTagsIds"


def index_vault(cfg: dict, full: bool = False, paths=None, quiet: bool = False, embedder=None,
                backfill: bool | None = None, progress=None) -> dict:
    """`backfill` (default: only for whole-vault runs) embeds every chunk still without a vector —
    the catch-up for notes written while no embedder was available or on another machine."""
    from . import vectors
    started = now_ms()
    db = open_db(cfg["db"])
    vectors.ensure_schema(db)
    summary = {"indexed": 0, "skipped": 0, "removed": 0, "edges": 0,
               "annotated_edges": 0, "dangling": 0, "invalid_rel": 0, "legacy_rel": 0}
    vault = cfg["vault"]
    vectors._VAULT_ROOT["root"] = vault
    vectors.configure_chunking(cfg)
    own_embedder = embedder is None
    emb = embedder if embedder is not None else vectors.Embedder(cfg)
    reembed = vectors.check_model(db, emb)
    # VP-14: keywords derived from vocabulary tags reach unchanged notes only on a full pass; run it once.
    from .db import get_meta
    if not paths and get_meta(db, "keywordsFromTags") != "2":
        full = True
    # 0.13: turning enrichment keys on (or pointing at another key file) re-chunks every note once.
    keys_now = vectors._CHUNK["keys_path"] if vectors._CHUNK.get("keys") else ""
    if not paths and (get_meta(db, vectors.KEYS_META) or "") != keys_now:
        full = True
    # R-VAULT-013.C14 (#37): a new embedded-text rule re-chunks every note once; chunks whose embedded text
    # changed get a new hash, lose their vector and are re-embedded, the others keep theirs.
    if not paths and (get_meta(db, vectors.EMBED_RULE_META) or "") != vectors.EMBED_RULE:
        full = True
    # R-VAULT-022.C11 (#41): tags that are inventory ids count as projects; when the inventory's ids differ from
    # those the index last derived with, unchanged notes reach the new derivation only on a full pass.
    project_ids = load_inventory_ids(cfg)
    project_ids_key = ",".join(sorted(project_ids))
    if not paths and (get_meta(db, PROJECT_IDS_META) or "") != project_ids_key:
        full = True
    vec_sum = {"embedded": 0, "pending_written": 0}

    if paths:
        files = [p if p.startswith(vault) else os.path.join(vault, p) for p in paths]
    else:
        files = walk_vault(vault, cfg["ignoreDirs"])
    name_index = build_name_index(vault, cfg["ignoreDirs"])
    vocabulary = declared_keywords(vault)

    def _vectors_current(db, rel_path):
        # A hub has no chunks by design (VP-10); anything else without chunks needs indexing.
        return vectors.has_chunks(db, rel_path) or _stored_hub(db, rel_path)

    drop_hub_vectors(db)

    def index_one(abs_path):
        rel_path = os.path.relpath(abs_path, vault)
        try:
            st = os.stat(abs_path)
        except OSError:
            return
        mtime = iso_from_ms(mtime_ms(st))

        if not full:
            existing = db.get("SELECT updated_at, content_hash FROM nodes WHERE path = ?", rel_path)
            if existing and existing["updated_at"] == mtime and _vectors_current(db, rel_path):
                summary["skipped"] += 1
                return

        with open(abs_path, "rb") as fh:
            raw = fh.read().decode("utf-8", errors="replace")
        digest = hashlib.sha1(raw.encode("utf-8", errors="surrogatepass")).hexdigest()[:16]

        if not full:
            existing = db.get("SELECT updated_at, content_hash FROM nodes WHERE path = ?", rel_path)
            if existing and existing["content_hash"] == digest and _vectors_current(db, rel_path):
                db.run("UPDATE nodes SET updated_at = ?, indexed_at = datetime('now') WHERE path = ?", mtime, rel_path)
                summary["skipped"] += 1
                return

        parsed = parse_note(raw)
        fm, body, semantic_links = parsed["frontmatter"], parsed["body"], parsed["links"]
        tags = extract_tags(fm, body)
        # VP-14: a tag that is a vocabulary keyword (#swiftui) also scopes as one; --keyword swiftui missed a
        # note tagged swiftui whose keywords named only swift.
        keywords = extract_keywords(fm)
        keywords += [k for k in keywords_from_tags(tags, vocabulary) if k not in keywords]
        segments = rel_path.split(os.sep)
        projects = note_projects(fm, rel_path, cfg, tags, project_ids)

        fm_title = fm.get("title")
        node = {
            "path": rel_path,
            "title": js_str(fm_title if truthy(fm_title) else _basename_md(rel_path)),
            "type": _normalize_enum(fm.get("type"), list(NOTE_TYPES.keys()), ""),
            "area": segments[0] if len(segments) > 1 else "",
            "project": (projects[0] if projects else ""),
            "projects": dumps(projects),
            "status": _normalize_enum(fm.get("status"), STATUSES, DEFAULT_STATUS),
            "confidence": js_str(coalesce(fm.get("confidence"), DEFAULT_CONFIDENCE)).lower(),
            "source": js_str(coalesce(fm.get("source"), "")),
            "tags": dumps(tags),
            "keywords": dumps(keywords),
            "summary": _first_meaningful_line(body),
            "word_count": _count_words(body),
            "created": js_str(coalesce(fm.get("created"), "")),
            "updated_at": mtime,
            "content_hash": digest,
        }
        db.run_named("""
      INSERT INTO nodes (path, title, type, area, project, projects, status, confidence, source,
                         tags, keywords, summary, word_count, created, updated_at, content_hash)
      VALUES (:path, :title, :type, :area, :project, :projects, :status, :confidence, :source,
              :tags, :keywords, :summary, :word_count, :created, :updated_at, :content_hash)
      ON CONFLICT(path) DO UPDATE SET
        title = excluded.title, type = excluded.type, area = excluded.area,
        project = excluded.project, projects = excluded.projects, status = excluded.status,
        confidence = excluded.confidence, source = excluded.source,
        tags = excluded.tags, keywords = excluded.keywords, summary = excluded.summary,
        word_count = excluded.word_count, created = excluded.created,
        updated_at = excluded.updated_at, content_hash = excluded.content_hash,
        indexed_at = datetime('now')
    """, node)
        db.run("DELETE FROM node_fts WHERE path = ?", rel_path)
        fts_body = _utf16_slice(body, cfg["maxFtsBytes"]) if st.st_size > cfg["maxFtsBytes"] else body
        extra = vectors.keys_fts_text(rel_path)
        db.run("INSERT INTO node_fts (path, title, tags, headings, body) VALUES (?, ?, ?, ?, ?)",
               rel_path, node["title"], " ".join(tags), " · ".join(_extract_headings(body)),
               fts_body + ("\n" + extra if extra else ""))

        # VP-10: hubs (index pages, MoCs, the tag/keyword/project lists) get no vectors — their topic
        # lists sit close to every query and took top vector slots without answering anything.
        hub = is_hub(rel_path, node["type"], tags)
        cr = vectors.write_chunks(db, rel_path, [] if hub else vectors.chunk_note(node["title"], keywords, body, rel_path), emb)
        vec_sum["embedded"] += cr["embedded"]
        vec_sum["pending_written"] += cr["pending"]

        db.run("DELETE FROM edges WHERE src_path = ?", rel_path)
        db.run("DELETE FROM tags WHERE path = ?", rel_path)
        db.run("DELETE FROM issues WHERE path = ?", rel_path)
        for tag in tags:
            db.run("INSERT OR IGNORE INTO tags (path, tag) VALUES (?, ?)", rel_path, tag)
        db.run("DELETE FROM keywords WHERE path = ?", rel_path)
        for kw in keywords:
            db.run("INSERT OR IGNORE INTO keywords (path, keyword) VALUES (?, ?)", rel_path, kw)
        write_projects(db, rel_path, projects)

        def issue(kind, detail):
            db.run("INSERT OR IGNORE INTO issues (path, kind, detail) VALUES (?, ?, ?)", rel_path, kind, detail)

        annotations = set()
        for link in semantic_links:
            annotations.add(strip_wikilink(link["target"]).lower())
            if not link["relValid"]:
                summary["invalid_rel"] += 1
                issue("invalid-rel", js_str(coalesce(link["relRaw"], "")))
            elif link["relLegacy"]:
                summary["legacy_rel"] += 1
                issue("legacy-rel", f"{js_str(link['relRaw'])} -> {link['rel']}")

        body_links = extract_wikilinks(body)
        emitted = set()

        def write_edge(target_raw, rel, weight, annotated, link_text=None, is_embed=False, note=None):
            resolved = resolve_link(target_raw, rel_path, name_index)
            key = f"{resolved['path']}|{rel}"
            if key in emitted:
                return
            emitted.add(key)
            db.run("""
      INSERT OR REPLACE INTO edges (src_path, dst_path, rel, weight, link_text, is_embed, annotated, note)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, rel_path, resolved["path"], rel, weight, coalesce(link_text, ""),
                   1 if is_embed else 0, 1 if annotated else 0, coalesce(note, ""))
            summary["edges"] += 1
            if annotated:
                summary["annotated_edges"] += 1
            if not resolved["exists"]:
                summary["dangling"] += 1
                issue("dangling-link", resolved["path"])
            if resolved["ambiguous"]:
                issue("ambiguous-link", target_raw)

        for link in semantic_links:
            write_edge(link["target"], link["rel"], link["weight"], True, note=link["note"])
        for link in body_links:
            if strip_wikilink(link["target"]).lower() in annotations:
                continue
            write_edge(link["target"], UNTYPED_REL,
                       rel_weight("part-of") if link["isEmbed"] else UNTYPED_WEIGHT,
                       False, link_text=link["alias"], is_embed=link["isEmbed"])
        summary["indexed"] += 1

    on_disk = set()
    for abs_path in files:
        on_disk.add(os.path.relpath(abs_path, vault))
        try:
            with db.transaction():
                index_one(abs_path)
        except Exception as err:  # one bad note must not stop the index
            if not quiet:
                print(f"WARN {os.path.relpath(abs_path, vault)}: {err}", file=sys.stderr)

    if not paths:
        stored = [r["path"] for r in db.all("SELECT path FROM nodes")]
        for path in stored:
            if path in on_disk:
                continue
            with db.transaction():
                db.run("DELETE FROM nodes WHERE path = ?", path)
                db.run("DELETE FROM node_fts WHERE path = ?", path)
                db.run("DELETE FROM issues WHERE path = ?", path)
                vectors.remove(db, path)
                summary["removed"] += 1

    if backfill is None:
        backfill = not paths
    vec_out = {"available": emb.available, "embedded": vec_sum["embedded"], "reembed_all": reembed}
    if backfill:
        bf = vectors.backfill(db, emb, progress=progress)
        vec_out["embedded"] += bf["embedded"]
        if bf.get("reason"):
            vec_out["reason"] = bf["reason"]
    vec_out["pending"] = db.get("SELECT COUNT(*) AS c FROM chunks WHERE vec IS NULL")["c"]
    if not emb.available:
        vec_out["reason"] = emb.reason
    summary["vectors"] = vec_out
    if own_embedder:
        emb.close()
    set_meta(db, "last_indexed", now_iso())
    set_meta(db, "vault_path", vault)
    if full:
        set_meta(db, "last_full_index", now_iso())
        if not paths:
            set_meta(db, "keywordsFromTags", "2")
            set_meta(db, PROJECT_IDS_META, project_ids_key)
    if not paths:
        vectors.record_keys(db)
    result = {**summary, "elapsed_ms": now_ms() - started, "vault": vault, "db": cfg["db"]}
    db.close()
    return result


# ── helpers ──────────────────────────────────────────────────────────────────


def _stored_hub(db, rel_path) -> bool:
    row = db.get("SELECT type, tags FROM nodes WHERE path = ?", rel_path)
    if not row:
        return False
    try:
        tags = json.loads(row["tags"] or "[]")
    except ValueError:
        tags = []
    return is_hub(rel_path, row["type"], tags if isinstance(tags, list) else [])


def drop_hub_vectors(db) -> int:
    """Remove chunk vectors of notes that are hubs (VP-10) — indexed before hubs went unembedded,
    or made a hub by a tag change. Cheap: one pass over the nodes that still have chunks."""
    from . import vectors
    rows = db.all("SELECT n.path, n.type, n.tags FROM nodes n WHERE EXISTS (SELECT 1 FROM chunks c WHERE c.path = n.path)")
    hubs = []
    for r in rows:
        try:
            tags = json.loads(r["tags"] or "[]")
        except ValueError:
            tags = []
        if is_hub(r["path"], r["type"], tags if isinstance(tags, list) else []):
            hubs.append(r["path"])
    if hubs:
        with db.transaction():
            for path in hubs:
                vectors.remove(db, path)
    return len(hubs)


def walk_vault(root: str, ignore_dirs) -> list[str]:
    ignore = set(ignore_dirs)
    out = []
    stack = [root]
    while stack:
        d = stack.pop()
        try:
            entries = list(os.scandir(d))
        except OSError:
            continue
        for entry in entries:
            if entry.name.startswith(".") or entry.name in ignore:
                continue
            full = os.path.join(d, entry.name)
            # Dirent types, not stat: a symlink is neither file nor directory.
            if entry.is_dir(follow_symlinks=False):
                stack.append(full)
            elif entry.is_file(follow_symlinks=False) and os.path.splitext(entry.name)[1].lower() == ".md":
                out.append(full)
    return sorted(out, key=utf16_key)


def build_name_index(root, ignore_dirs) -> dict:
    index: dict = {}
    for abs_path in walk_vault(root, ignore_dirs):
        rel = os.path.relpath(abs_path, root)
        index.setdefault(_basename_md(rel).lower(), []).append(rel)
    return index


def _basename_md(p: str) -> str:
    """path.basename(p, '.md')"""
    b = p.rstrip("/").rsplit("/", 1)[-1]
    return b[:-3] if b.endswith(".md") and b != ".md" else b


def resolve_link(target_raw, source_rel, name_index) -> dict:
    target = strip_wikilink(target_raw)

    # Relative targets resolve against the LINKING note's directory first.
    if target.startswith("./") or target.startswith("../") or "/../" in target:
        with_ext = target if target.endswith(".md") else f"{target}.md"
        resolved = "/".join(os.path.normpath(os.path.join(os.path.dirname(source_rel) or ".", with_ext)).split(os.sep))
        # A link escaping the vault root cannot refer to a note; report it instead.
        if not resolved.startswith(".."):
            candidates = name_index.get(_basename_md(resolved).lower(), [])
            return {"path": resolved, "exists": resolved in candidates, "ambiguous": False}

    if "/" in target:
        with_ext = target if target.endswith(".md") else f"{target}.md"
        candidates = name_index.get(_basename_md(with_ext).lower(), [])
        if with_ext in candidates:
            return {"path": with_ext, "exists": True, "ambiguous": False}
        suffix = next((c for c in candidates if c.endswith(f"/{with_ext}")), None)
        if suffix:
            return {"path": suffix, "exists": True, "ambiguous": False}
        return {"path": with_ext, "exists": False, "ambiguous": False}

    candidates = name_index.get(_basename_md(target).lower())
    if not candidates:
        return {"path": f"{target}.md", "exists": False, "ambiguous": False}
    if len(candidates) == 1:
        return {"path": candidates[0], "exists": True, "ambiguous": False}

    # Ambiguous: prefer the candidate sharing the longest directory prefix with the source.
    src_dir = (os.path.dirname(source_rel) or ".").split(os.sep)
    best, best_score = candidates[0], -1
    for candidate in candidates:
        parts = (os.path.dirname(candidate) or ".").split(os.sep)
        score = 0
        while score < len(parts) and score < len(src_dir) and parts[score] == src_dir[score]:
            score += 1
        if score > best_score:
            best_score, best = score, candidate
    return {"path": best, "exists": True, "ambiguous": True}


def _normalize_enum(value, allowed, fallback):
    v = trim(js_str(coalesce(value, ""))).lower()
    return v if v in allowed else fallback


def _count_words(body: str) -> int:
    return len([w for w in re.split(S + "+", body) if w])


_HEADING = re.compile(ML_START + r"#{1,6}[ \t]+(" + DOT + r"+)" + ML_END)


def _extract_headings(body: str) -> list[str]:
    return [trim(m.group(1)) for m in _HEADING.finditer(body)]


def _utf16_slice(s: str, n: int) -> str:
    """String.prototype.slice(0, n) — counts UTF-16 code units. A pair split in half leaves
    a lone surrogate, which SQLite stores as U+FFFD (as a JS UTF-8 encoder does)."""
    units = s.encode("utf-16-le", "surrogatepass")
    if len(units) <= 2 * n:
        return s
    cut = units[: 2 * n].decode("utf-16-le", "surrogatepass")
    if cut and 0xD800 <= ord(cut[-1]) <= 0xDBFF:
        cut = cut[:-1] + "�"
    return cut


def _first_meaningful_line(body: str) -> str:
    for line in re.split(r"\r?\n", body):
        t = trim(line)
        if not t or t.startswith("#") or t.startswith(">") or t.startswith("---"):
            continue
        if re.match(r"\A!?\[\[", t):
            continue
        return _utf16_slice(t.replace("**", ""), 220)
    return ""
