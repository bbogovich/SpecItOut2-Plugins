"""vg — vault graph CLI.

Every command prints a single JSON object to stdout and nothing else. Errors are JSON
too (`{"error": "..."}`) with exit code 2, so a skill can branch on the payload.
Output is deterministic: the same query against the same index prints the same bytes.
"""

from __future__ import annotations

import json
import os
from os import environ as _ENV
import sys

from ..config import init_config, load_config
from .capture import append_daily_log, capture_memory, capture_note, capture_troubleshooting, link_notes
from .indexer import index_vault
from .jscompat import UNDEF, coalesce, dumps, js_str, now_ms, to_number, trim, truthy
from .query import (
    CONTEXT_DEPTH, CONTEXT_LIMIT, ROUTE_MAX_HOPS, ROUTE_MIN_LINK, ROUTE_MIN_STRENGTH,
    context, doctor, find_path, hybrid_search, list_area, list_keywords, list_recent, list_tags, neighborhood,
    node_detail, normalise_keywords, read_note, recency_question, recency_search, route, search, search_signal, session_check, stats, with_db,
)
from .semantics import NOTE_TYPES, RELATIONS, rel_groups
from .telemetry import (
    collect_hubs_skipped, collect_match, collect_results, note_created_event, publish_event, query_event,
    should_log_query, take_log_only,
)

HELP = """vg — vault graph CLI (all output is JSON)

READ
  context <question>        Seeds (bm25 full text fused with chunk vectors when an embedder is
                            installed) + weighted graph expansion. Start here.
                            --retrieval text|vector|hybrid (default hybrid) picks the seed source
                            --entity-links: also seed from notes the query names by title (opt-in)
                            --brief: matches and linked notes only (titles, sections, summaries),
                            without the edge list — about a third of the tokens
  search <term>             Ranked note search (no bodies returned); --hybrid ranks by full text and
                            meaning together, as context does (capture checks)
  node <note>               One note: metadata, typed in/out links
  neighborhood <note...>    Weighted typed expansion from seed notes
  path <src> <dst>          Shortest semantic link path
  route "<from>" "<to>"     EXPERIMENTAL: strongest link paths between the notes matching two
                            queries (--from-keyword / --to-keyword, --limit routes, --depth hops,
                            --min-strength (0.02); links touching an intermediate note must
                            pass --min-link (0.6), --rel and --via-keyword)
  tags [tag]                Tag inventory, or notes carrying a tag
  keywords [keyword]        Keyword inventory, or notes carrying a keyword
  projects                  Project inventory (Projects/projects.md) with note counts, and ids
                            notes carry that it does not define
  projects backfill [--out FILE]   Dry run: notes whose `projects:` would change, with reasons
  projects backfill --apply FILE   Write `projects:` from a reviewed plan (drops legacy `project:`)
  area <Area>               Notes under a vault area
  recent                    Recently updated notes
  read <note>               Full note text (use --section to narrow; --raw adds the edit hash)
  tree                      Every indexed note by folder, read-only notes marked

WRITE (an unrecognised flag is refused before anything is written)
  capture <title>           Create a note (--type --body --tags --keywords K[,K] --link
                            --confidence --project P[,P] --supersedes); --project writes
                            `projects: [...]`, ids from the project inventory. Without --project
                            the working directory's project is used (--project none: no project)
  memory <decision>         AI-optimised memory note (--why --how-to-apply, plus capture's flags)
  trouble <symptom>         Troubleshooting note (--root-cause --fix --prevention, plus capture's flags)
  log <entry>               Append to today's daily work log (--tags --links --date --section)
  link <note> <spec...>     Add or strengthen links (target:rel:weight:note, or --link); strong links
                            are reciprocated; --replace re-types a link to the same target
  unlink <note> <target[:rel]...>  Remove links (the target's reciprocal is kept)
  meta <note>               Change keywords/tags in place: --add-keywords K[,K] --remove-keywords K
                            --add-tags T --remove-tags T (nothing else in the note changes)
  edit <note>               Replace a note (--expect HASH, --file PATH|- or --json)
  --keywords K[,K]          Write commands: the note's scope keywords. Not --keyword, which is
                            the query flag; a note without keywords is invisible to scoped queries
                            (add them later with `vg meta <note> --add-keywords K`)
  --allow-similar           capture/memory/trouble/edit: write even when an existing note is a near-copy
                            (cosine ≥ 0.97, R-VAULT-046; 0.90–0.97 is returned as nearCopy), e.g. a deliberate templated sibling
  --allow-dangling          capture/memory/trouble/link/edit: allow a link to a note that does not
                            exist yet (otherwise refused, naming the nearest notes)

MAINTENANCE
  index [--full]            Index the vault (incremental by default)
  feedback <queryId> --question "<what you needed>" --useful <note> [--useful …] | --none | --absent [--note N]
                            --absent: nothing returned helped and the vault did not hold it (a capture check
                            that came back empty) — a correct absence, counted apart from misses (VP-20).
                            feedback backfill-captures: record earlier captures from the telemetry logs.
                            After using a query's results: which of them your answer relied on
                            (R-VAULT-041). Stored in the query log tables (~/.specitout/vault-log.sqlite),
                            which survive index rebuilds. feedback stats [--days N] [--by retrieval|
                            command|keyword|store|ranking|day|project] · feedback recent [--limit N] [--days N];
                            self-test actors (SPECITOUT_ACTOR=test:…) are left out unless --include-tests
  proposals add|status|assess|list|show|runs
                            Retrieval-improvement ledger (a file, survives index rebuilds): add
                            --title --area --proposal [--evidence …] [--query-id …] [--impact]; repeats
                            aggregate. status <ID> --set open|accepted|rejected|done [--note];
                            assess --summary [--queries N --useful N --weak N --source]
  move <note> <folder> [--name N] [--apply]
                            Move (or rename) a note; references that spell its path (or its old
                            name) are rewritten, chunk vectors carried over. Dry run without --apply
  delete <note> [--keep-links] [--apply]
                            Move a note to <vault>/.trash/<stamp>/, drop the links to it and turn
                            body wikilinks to it into plain text (--keep-links leaves them dangling)
  merge <keep> <absorb> [--file PATH|-] [--expect-keep H --expect-absorb H] [--apply]
                            Collapse <absorb> into <keep>: the dry run returns both texts and a
                            draft; --apply writes the given text to <keep>, points every reference
                            to <absorb> at <keep>, and trashes <absorb>
  relink [--apply]          Repair dangling links that spell a path that no longer exists: each is
                            pointed at the one note now having that file name (ambiguous or missing
                            names, and name-only links, are listed, not changed). Dry run without --apply
  supersessions             Every newer/older pair from supersedes links, their inverse and the
                            `supersedes:` field, both notes described
  inbox [note] [--neighbours] [--limit N]
                            Inbox notes with suggested folders (links, capture routing, and with a
                            note or --neighbours, the folders of its nearest notes by meaning)
  terms keyword|tag [list | rename <old> <new> | drop <t> [--apply]
        | declare <t> --description D [--section S] | undeclare <t>]
                            The global lists: inventory joined with KEYWORDS.md / tags.md;
                            rename/drop rewrite every writable note's front matter
  superseded [--apply] [--types memory,decision,troubleshooting|all]
                            Notes another note supersedes that still say `status: active` (dry run);
                            --apply sets `status: superseded` so retrieval stops returning them.
                            capture/memory/trouble --supersedes <old> does this for each new correction
  vectors status|build|sync Chunk vectors (R-VAULT-043): status; build = embed the whole vault
                            (--reembed discards existing vectors); sync = catch up with notes changed
                            outside the client and embed chunks still without a vector
  enrich [status] [--limit N] [--path P …] [--workers N] [--model M] [--auto]
                            Enrichment keys (0.13): a local model (LM Studio) writes questions, queries
                            and aliases per note into the index's key file; they are indexed as extra
                            chunks and full-text terms. status = notes with current/stale/missing keys.
                            --auto uses only an already-loaded model (run after captures and at session
                            start). Read-only areas and daily logs are never sent; loopback servers only
  watch                     Reindex continuously as notes change
  serve                     HTTP API for the desktop app
  stats | doctor            Graph health (doctor also lists inbox notes without a project and
                            the project ids notes carry that the inventory does not define)
  session-check             Whether today's work was captured and logged
  curation [--days N]       Curator input from the query logs: busiest relates-to links,
                            unlabelled hub candidates, zero-result and any-term queries, and
                            queries reported --absent that no capture followed;
                            vg serve replays are left out unless --include-serve, and
                            agent:compare* / bench* actors unless --include-compare
  vocab | config            Vocabulary and effective configuration
  schema                    Index tables, columns, indexes and row counts
  sql "<statement>"         Run one read-only SQL statement (--limit, default 200)

RETRIEVAL SIGNALS AND SWITCHES
  search/context results carry terms_matched (of `terms`); weak_match is set when no result covers
  more than one term of a several-term query (VP-9), and in hybrid when the best chunk similarity is
  below the weak-match level, also beside a full-text match covering every term (VP-3).
  Vector floor and weak-match level are per model (arctic-embed-m 0.256 / 0.397 with key chunks, 0.245 /
  0.367 without; bge-small 0.60 / 0.70); an index can carry its own calibration
  (runtime/eval/calibrate_thresholds.py --write), used while it holds that model. VG_VECTOR_FLOOR /
  VG_WEAK_AT [embedder.vectorFloor / embedder.weakAt] override both; `vectors status` shows the source.
  Model: snowflake-arctic-embed-m-v1.5 once installed (setup_embedder.sh), else bge-small-en-v1.5;
  [embedder.model] picks a model directory, VG_QUERY_PREFIX [embedder.queryPrefix] the query instruction.
  Keys: VG_ENRICH=<file>|off [enrichment.file], default <index>-keys.jsonl beside the index.
  Experiments (environment, or the config key in brackets), measured with runtime/eval first:
  VG_FUSION=weighted [fusion]       hybrid lists weighted by their own confidence (VP-8)
  VG_PHRASE_FIRST=1 [phraseFirst]   a capitalised multi-word name is tried as a phrase first
  VG_RERANK=1 [reranker.enabled]    a cross-encoder (ms-marco-MiniLM-L6-v2, setup_embedder.sh --reranker)
                                    re-orders the top 20 fused candidates of natural-language questions
  VG_CONTEXT_SEEDS=N                direct matches in a default context answer (3; the rest is expansion)
  VG_FTS_RANKING=coverage [ranking] query-coverage full-text ordering
  Postgres full text re-ranks a 400-row window by BM25 and puts verbatim literal tokens first (trigram
  index); VG_PG_IDF=0 / VG_PG_TRGM=0 turn these off, VG_PG_WINDOW=N sets the window, VG_PG_RANK=cd and
  VG_PG_PHRASE_PARTS=1 are older experiments (both measured worse)
  VG_LOG_DB=<file>                  query-log tables elsewhere (the test suite's throwaway log)

COMMON FLAGS
  --limit N --depth N --rel <rel|group,...> --type T --tag T
  --keyword K[,K]           Narrow the search scope; repeatable, ANDed
  --also "A | B"            context: up to three alternative phrasings of the question, fused with it
                            by reciprocal rank (different vocabulary: synonyms, symptom vs cause)
  --project P[,P]           search/context: keep notes in any of these projects (ids from
                            `vg projects`), and in the predecessor and related projects the
                            inventory names for them (the answer's scope.projects_followed);
                            seeds only, expansion still reaches general notes
  --project-strict          with --project: the named projects alone, none followed
  --typed-only --include-stale --pretty --vault PATH --db PATH
  --skip P1,P2              neighborhood: walk through these notes but do not return them
                            (the previous round's results, when expanding iteratively)
  --include-hubs            Return and traverse index/MOC hubs (skipped by default)
  --include-excluded        Ignore the config's exclude.folders / exclude.tags
"""


class _Exit(Exception):
    def __init__(self, code):
        self.code = code


# Switches that never take a value, so `vg link A --replace B:implements:0.8` keeps B as a
# positional argument instead of reading it as the switch's value.
SWITCHES = {"replace", "allow-dangling", "allow-similar", "none", "absent", "brief", "entity-links", "keep-links", "neighbours",
            "project-strict", "hybrid"}


def parse_argv(argv):
    """Repeated flags collect into a list; `--flag` with no value is True."""
    flags: dict = {}
    positional = []
    i = 0
    while i < len(argv):
        token = argv[i]
        if not token.startswith("--"):
            positional.append(token)
            i += 1
            continue
        eq = token.find("=")
        if eq != -1:
            key, value = token[2:eq], token[eq + 1:]
        else:
            key = token[2:]
            nxt = argv[i + 1] if i + 1 < len(argv) else None
            if nxt is not None and not nxt.startswith("--") and key not in SWITCHES:
                value = nxt
                i += 1
            else:
                value = True
        if key in flags:
            prev = flags[key]
            flags[key] = (prev if isinstance(prev, list) else [prev]) + [value]
        else:
            flags[key] = value
        i += 1
    return flags, positional


def split_list(value):
    if value is None:
        return UNDEF
    if isinstance(value, list):
        return [part for v in value for part in js_str(v).split(",")]
    return [p for p in (trim(s) for s in js_str(value).split(",")) if p]


def parse_link_flags(f, extra):
    out = []
    if f.get("links-json") is not None:
        try:
            parsed = json.loads(js_str(f["links-json"]))
        except ValueError as err:
            raise ValueError(f"--links-json is not valid JSON: {err}") from err
        if isinstance(parsed, list):
            out.extend(parsed)
    raw = f.get("link")
    specs = [] if raw is None else (raw if isinstance(raw, list) else [raw])
    for spec in [*specs, *(extra or [])]:
        if not truthy(spec):
            continue
        parts = js_str(spec).split(":")
        target = parts[0]
        if not target:
            continue
        rel = parts[1] if len(parts) > 1 else ""
        weight = parts[2] if len(parts) > 2 else ""
        note = ":".join(parts[3:])
        out.append({"target": target, "rel": rel or None,
                    "weight": to_number(weight) if weight else None, "note": note or None})
    return out


def _flag(flags, key):
    return flags.get(key, UNDEF)


def _num_flag(flags, key):
    return to_number(flags[key]) if flags.get(key) is not None else UNDEF


def capture_input(f, positional_args):
    title = f.get("title")
    return {
        "title": title if title is not None else (" ".join(positional_args) if positional_args else UNDEF),
        "type": _flag(f, "type"),
        "slug": _flag(f, "slug"),
        "body": _flag(f, "body"),
        "tags": split_list(f.get("tags")),
        "keywords": split_list(f.get("keywords")),
        "project": _flag(f, "project"),
        "status": _flag(f, "status"),
        "confidence": _flag(f, "confidence"),
        "source": _flag(f, "source"),
        "session": _flag(f, "session"),
        "path": _flag(f, "path"),
        "supersedes": split_list(f.get("supersedes")),
        "overwrite": truthy(f.get("overwrite")),
        "backlink": False if f.get("backlink") == "false" else UNDEF,
        "links": parse_link_flags(f, []),
        "allowDangling": truthy(f.get("allow-dangling")),
        "allowSimilar": truthy(f.get("allow-similar")),
    }


# Write commands refuse a flag they do not define (SpecItOut#53): a silently ignored
# `--keyword` wrote notes no scoped query could find. Read commands keep accepting extra flags.
_GLOBAL_FLAGS = {"vault", "db", "config", "port", "pretty", "help"}
_CAPTURE_FLAGS = {"title", "type", "slug", "body", "tags", "keywords", "project", "status", "confidence",
                  "source", "session", "path", "supersedes", "overwrite", "backlink", "link", "links-json",
                  "allow-dangling", "allow-similar"}
WRITE_FLAGS = {
    "capture": _CAPTURE_FLAGS,
    "memory": _CAPTURE_FLAGS | {"decision", "why", "how-to-apply", "apply", "alternatives", "evidence"},
    "trouble": _CAPTURE_FLAGS | {"symptom", "root-cause", "cause", "fix", "prevention", "tried", "environment"},
    "log": {"entry", "date", "time", "section", "tags", "links"},
    "link": {"link", "links-json", "replace", "backlink", "allow-dangling"},
    "unlink": set(),
    "meta": {"add-keywords", "remove-keywords", "add-tags", "remove-tags"},
    "move": {"name", "apply"},
    "delete": {"apply", "keep-links"},
    "merge": {"file", "expect-keep", "expect-absorb", "apply"},
    "relink": {"apply"},
}
WRITE_FLAGS["troubleshooting"] = WRITE_FLAGS["trouble"]
WRITE_FLAGS["daily"] = WRITE_FLAGS["log"]


def unknown_write_flag(command, flags):
    """The refusal message for the first flag `command` does not define, or None."""
    allowed = WRITE_FLAGS.get(command)
    if allowed is None:
        return None
    for key in flags:
        if key in allowed or key in _GLOBAL_FLAGS:
            continue
        import difflib
        near = difflib.get_close_matches(key, sorted(allowed), 1, 0.6)
        hint = f" (did you mean --{near[0]}?)" if near else ""
        return f"unknown flag --{key} for {command}{hint}. Nothing was written. Run `vg help` for the flags."
    return None


def _undef_to_none(d: dict) -> dict:
    """Capture functions read absent values as None; UNDEF is only for JSON omission."""
    return {k: (None if v is UNDEF else v) for k, v in d.items()}


def describe_query(command, args):
    def g(k, default):
        v = args.get(k, UNDEF)
        return default if v is UNDEF or v is None else v
    # The keyword scope is part of what ran: without it, curation's zero_result list merges a
    # mistyped scope with a real vault gap (R-VAULT-006, vault/api.md).
    kws = normalise_keywords(g("keyword", None))
    scope = f"; keyword={','.join(kws)}" if kws else ""
    if command == "search":
        if truthy(g("hybrid", None)):
            return f"FTS5 MATCH {dumps(g('term', ''))} + chunk vectors, reciprocal rank fusion" + scope
        return (f"FTS5 MATCH {dumps(g('term', ''))} + tag match, ranked by "
                "fts x confidence x status x typeBoost x recency" + scope)
    if command == "context":
        rel = g("rel", None)
        return (f"seed: FTS5 MATCH {dumps(g('question', ''))} (top {js_str(g('seeds', 3))}); "
                f"expand: weighted traversal depth {js_str(g('depth', CONTEXT_DEPTH))}, limit {js_str(g('limit', CONTEXT_LIMIT))}, "
                f"minRelevance {js_str(g('minRelevance', 0.15))}" + (f", rel={js_str(rel)}" if truthy(rel) else "")
                + scope)
    if command == "neighborhood":
        seeds = g("seeds", [])
        return (f"weighted expansion from {len(seeds)} seed(s), "
                f"depth {js_str(g('depth', 2))}, limit {js_str(g('limit', 40))}" + scope)
    if command == "route":
        return (f"route {dumps(g('from', ''))} -> {dumps(g('to', ''))}: Dijkstra on -ln(weight x hop decay), "
                f"maxHops {js_str(g('depth', ROUTE_MAX_HOPS))}, routes {js_str(g('limit', 3))}, "
                f"minLink {js_str(g('minLink', ROUTE_MIN_LINK))}, minStrength {js_str(g('minStrength', ROUTE_MIN_STRENGTH))}")
    if command == "path":
        return f"shortest semantic path {js_str(args.get('from', UNDEF))} -> {js_str(args.get('to', UNDEF))}, maxHops {js_str(args.get('maxHops', UNDEF))}"
    return None


def _organize_command(cfg, command, flags, args):
    """Curation writes (organize.py): dry run unless --apply."""
    from . import organize as O
    from .capture import CaptureError
    apply = flags.get("apply")
    if isinstance(apply, str) and apply.lower() not in ("true", "1", "yes"):
        args.insert(0, apply)   # `--apply` written before the note swallowed it
        apply = True
    apply = truthy(apply)
    a = lambda i: args[i] if len(args) > i else None
    try:
        if command == "move":
            if not a(0) or a(1) is None:
                return {"error": "move needs a note and a destination folder: move <note> <folder> [--name N] [--apply]"}
            name = flags.get("name")
            return O.move_note(cfg, a(0), a(1), name if isinstance(name, str) else None, apply)
        if command == "delete":
            if not a(0):
                return {"error": "delete needs a note: delete <note> [--keep-links] [--apply]"}
            return O.delete_note(cfg, a(0), apply, truthy(flags.get("keep-links")))
        if command == "merge":
            if not a(0) or not a(1):
                return {"error": "merge needs two notes: merge <keep> <absorb> [--file PATH|-] [--apply]"}
            text = None
            source = flags.get("file")
            if source == "-" or source is True:
                text = sys.stdin.read()
            elif isinstance(source, str):
                with open(source, "rb") as fh:
                    text = fh.read().decode("utf-8", errors="replace")
            ek, ea = flags.get("expect-keep"), flags.get("expect-absorb")
            return O.merge_notes(cfg, a(0), a(1), text, ek if isinstance(ek, str) else None,
                                 ea if isinstance(ea, str) else None, apply)
        if command == "supersessions":
            return O.supersessions(cfg)
        if command == "relink":
            return O.relink(cfg, apply)
        if command == "inbox":
            limit = flags.get("limit")
            return O.inbox(cfg, a(0), int(to_number(limit)) if limit not in (None, True) else None,
                           truthy(flags.get("neighbours")))
        # terms <keyword|tag> [list | rename OLD NEW | drop T | declare T --description D [--section S] | undeclare T]
        kind = (a(0) or "").rstrip("s")
        if kind not in ("keyword", "tag"):
            return {"error": "terms needs a kind: terms keyword|tag [list|rename|drop|declare|undeclare] …"}
        op = a(1) or "list"
        if op == "list":
            return O.terms(cfg, kind)
        if op == "rename":
            if not a(2) or not a(3):
                return {"error": "terms <kind> rename <old> <new> [--apply]"}
            return O.rename_term(cfg, kind, a(2), a(3), apply)
        if op == "drop":
            if not a(2):
                return {"error": "terms <kind> drop <term> [--apply]"}
            return O.rename_term(cfg, kind, a(2), None, apply)
        if op in ("declare", "undeclare"):
            if not a(2):
                return {"error": f"terms <kind> {op} <term>"}
            desc, sec = flags.get("description"), flags.get("section")
            return O.declare(cfg, kind, a(2), desc if isinstance(desc, str) else "",
                             sec if isinstance(sec, str) else None, remove=op == "undeclare")
        return {"error": f"Unknown terms operation: {op}"}
    except CaptureError as err:
        return {"error": str(err)}


def _inspection_or_edit(cfg, command, flags, args, joined):
    """`tree`, `schema`, `sql` (R-VAULT-035, R-VAULT-036) and `edit` (R-VAULT-034)."""
    if command == "tree":
        from .inspection import tree
        return with_db(cfg, lambda db: tree(db, cfg))
    if command == "schema":
        from .inspection import schema
        return with_db(cfg, schema)
    if command == "sql":
        from .inspection import run_sql
        limit = flags.get("limit")
        return run_sql(cfg, joined, None if limit is None else int(to_number(limit)))
    from .edit import compose_from_json, edit_note
    note = args[0] if args else None
    if not note:
        return {"error": "edit requires a note"}
    source = flags.get("file")
    if flags.get("json") is not None:
        try:
            payload = json.loads(js_str(flags["json"]))
        except ValueError as err:
            return {"error": f"--json is not valid JSON: {err}"}
        text = compose_from_json(payload.get("front_matter") or {}, payload.get("body"))
    elif source == "-" or source is True:
        text = sys.stdin.read()
    elif source is not None:
        with open(js_str(source), "rb") as fh:
            text = fh.read().decode("utf-8", errors="replace")
    else:
        text = None
    return edit_note(cfg, note, text, flags.get("expect"),
                     backlink=flags.get("backlink") != "false",
                     allow_dangling=truthy(flags.get("allow-dangling")),
                     allow_similar=truthy(flags.get("allow-similar")))


def _num_or_none(flags, key):
    v = flags.get(key)
    try:
        return None if v in (None, UNDEF) else int(v)
    except (TypeError, ValueError):
        return None


def _enrich_command(cfg, op, flags):
    """vg enrich status | enrich [--limit N] [--path P …] [--workers N] [--model M] [--auto] [--quiet]."""
    import sys as _sys
    from . import enrich as E
    from .db import open_db
    if op == "status":
        db = open_db(cfg["db"], readonly=True, create=False)
        try:
            return E.status(db, cfg)
        finally:
            db.close()
    if isinstance(op, str):
        raise ValueError(f"Unknown enrich operation: {op} (status, or no operation to generate)")
    paths = flags.get("path")
    paths = [p for p in (paths if isinstance(paths, list) else [paths]) if isinstance(p, str) and p] or None
    quiet = truthy(flags.get("quiet"))
    auto = truthy(flags.get("auto"))

    def progress(i, n):
        if not quiet and (i % 10 == 0 or i == n):
            print(f"  {i}/{n} notes", file=_sys.stderr, flush=True)
    try:
        return E.run(cfg, paths=paths, limit=int(_num_flag(flags, "limit") or 0),
                     workers=int(_num_flag(flags, "workers") or 0) or None,
                     model=_flag(flags, "model") if isinstance(_flag(flags, "model"), str) else None,
                     auto=auto, progress=progress)
    except E.EnrichError as err:
        if auto:   # a detached run after a capture: nothing loaded is not a failure
            return {"skipped": str(err)}
        return {"error": str(err)}


def _vectors_command(cfg, op, flags):
    """vg vectors status | build [--reembed] | sync — the vector half of the index (R-VAULT-043).
    build: chunk and embed the whole vault (the initial load; --reembed discards existing vectors).
    sync:  catch up with notes created, changed or deleted outside the client (Obsidian, another
           machine), and embed every chunk still without a vector."""
    import os
    import sys as _sys
    from .indexer import index_vault
    from .vectors import Embedder, ensure_schema, status
    from .db import open_db
    op = op if isinstance(op, str) else "status"
    if op == "status":
        db = open_db(cfg["db"])
        ensure_schema(db)
        emb = Embedder(cfg)
        try:
            return status(db, emb, cfg)
        finally:
            emb.close()
            db.close()
    if op not in ("build", "sync"):
        raise ValueError(f"Unknown vectors operation: {op} (status, build, sync)")
    if not os.path.isdir(cfg["vault"]):
        raise ValueError(f"Vault not found: {cfg['vault']}")
    if op == "build" and truthy(flags.get("reembed")):
        db = open_db(cfg["db"])
        ensure_schema(db)
        db.run("UPDATE chunks SET vec = NULL")
        db.run("DELETE FROM note_vectors")
        db.close()
    emb = Embedder(cfg)
    if not emb.available:
        raise ValueError(f"vector {op} needs an embedder: {emb.reason}")
    last = [0]

    def progress(n):
        if not truthy(flags.get("quiet")) and n - last[0] >= 2000:
            last[0] = n
            print(f"vectors: {n} chunks embedded", file=_sys.stderr)
    try:
        return {"operation": op, **index_vault(cfg, full=(op == "build"), embedder=emb, backfill=True,
                                               progress=progress, quiet=truthy(flags.get("quiet")))}
    finally:
        emb.close()


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    flags, positional = parse_argv(argv)
    command = positional[0] if positional else None
    args = positional[1:]
    out = sys.stdout

    def emit(data):
        out.write(dumps(data, pretty=truthy(flags.get("pretty"))) + "\n")
        out.flush()
        if isinstance(data, dict) and "error" in data:
            state["code"] = 2

    def emit_error(err):
        out.write(dumps({"error": str(err)}) + "\n")
        out.flush()
        raise _Exit(2)

    state = {"code": 0}

    if not command or command == "help" or truthy(flags.get("help")):
        out.write(HELP)
        return 0 if command else 1

    try:
        refused = unknown_write_flag(command, flags)
        if refused:
            emit_error(ValueError(refused))
        try:
            cfg = load_config({"vault": flags.get("vault"), "db": flags.get("db"),
                               "config": flags.get("config"), "port": flags.get("port")})
            from .db import configure_store
            configure_store(cfg)
        except Exception as err:
            emit_error(err)

        query_opts = {
            "limit": _num_flag(flags, "limit"),
            "depth": _num_flag(flags, "depth"),
            "rel": _flag(flags, "rel"),
            "type": _flag(flags, "type"),
            "project": _flag(flags, "project"),
            "projectStrict": truthy(flags.get("project-strict")) or UNDEF,
            "area": _flag(flags, "area"),
            "tag": _flag(flags, "tag"),
            "keyword": _flag(flags, "keyword"),
            "status": _flag(flags, "status"),
            "includeStale": truthy(flags.get("include-stale")),
            "typedOnly": truthy(flags.get("typed-only")),
            "includeHubs": truthy(flags.get("include-hubs")),
            "includeExcluded": truthy(flags.get("include-excluded")),
            "includeDaily": truthy(flags.get("include-daily")),
            "hopDecay": _num_flag(flags, "hop-decay"),
            "skip": _flag(flags, "skip"),
            "fromKeyword": _flag(flags, "from-keyword"),
            "minStrength": _num_flag(flags, "min-strength"),
            "minLink": _num_flag(flags, "min-link"),
            "viaKeyword": _flag(flags, "via-keyword"),
            "toKeyword": _flag(flags, "to-keyword"),
            "keywordExpand": False if _flag(flags, "keyword-expand") in ("off", "false", "0") else UNDEF,
            "direction": _flag(flags, "direction"),
            "minRelevance": _num_flag(flags, "min-relevance"),
            "seeds": _num_flag(flags, "seeds"),
            "also": _flag(flags, "also"),
            "hybrid": truthy(flags.get("hybrid")) or UNDEF,
            "section": _flag(flags, "section"),
            "raw": truthy(flags.get("raw")),
        }
        # From config, not a flag: the scope every query runs in. Kept out of query_opts'
        # logged arguments below so each log line does not repeat the whole config.
        scoped_opts = {**query_opts, "exclude": cfg["exclude"], "dailyDir": cfg["dailyDir"], "_cfg": cfg}
        command_start = now_ms()

        def emit_query(cmd, qargs, result, shape=None):
            log_only = take_log_only(result)
            qid = None
            if should_log_query(result):
                # Every query, errors included (VP-12), gets the transaction id agents report feedback
                # against; the same id goes into the daily log so curation can cite it.
                from .querylog import actor, new_id, record
                qid = new_id()
                result = {"queryId": qid, **result}
                record(cfg, qid, cmd, qargs.get("question") or qargs.get("term") or " ".join(
                    str(x) for x in (qargs.get("seeds") or [])), {**qargs, "keyword": flags.get("keyword")},
                       result, now_ms() - command_start)
            # The log keeps the full result; `shape` only changes what the caller reads (--brief).
            emit(shape(result) if shape and isinstance(result, dict) and "error" not in result else result)
            if not should_log_query(result):
                return
            pruned = {k: v for k, v in qargs.items() if v is not UNDEF}
            event = query_event(cmd, pruned, describe_query(cmd, qargs),
                                collect_results(result), now_ms() - command_start,
                                collect_hubs_skipped(result), collect_match(result, log_only))
            if qid:
                event["queryId"] = qid
            if actor():
                event["actor"] = actor()
            publish_event(cfg, event)

        def emit_capture(cmd, result):
            emit(result)
            if not isinstance(result, dict) or "error" in result:
                return
            if cmd != "log" and result.get("status") == "created":
                from .querylog import record_capture
                record_capture(cfg, cmd, result.get("path") or "")   # VP-20
                from .enrich import spawn_auto
                spawn_auto(cfg, [result.get("path") or ""])           # 0.13: keys for the new note, detached
            publish_event(cfg, note_created_event(cmd, result))

        joined = " ".join(args)
        a0 = args[0] if args else UNDEF   # a missing argument prints as "undefined" (see jscompat)
        a1 = args[1] if len(args) > 1 else UNDEF

        try:
            if command in ("search", "topic"):
                emit_query("search", {"term": joined, **query_opts},
                           with_db(cfg, lambda db: hybrid_search(db, joined, scoped_opts)
                                   if truthy(flags.get("hybrid")) else
                                   search_signal(db, joined, scoped_opts,
                                                 (recency_search if recency_question(joined)
                                                  else search)(db, joined, scoped_opts))))
            elif command in ("context", "ask"):
                from .brief import brief_context, wants_brief
                emit_query("context", {"question": joined, **query_opts},
                           with_db(cfg, lambda db: context(db, joined, {**scoped_opts, "_cfg": cfg,
                                                                         "retrieval": flags.get("retrieval"),
                                                                         "entityLinks": truthy(flags.get("entity-links"))})),
                           shape=brief_context if wants_brief(cfg, flags) else None)
            elif command in ("node", "info"):
                emit(with_db(cfg, lambda db: node_detail(db, a0)))
            elif command in ("neighborhood", "graph"):
                # Spread first, seed paths last, so `seeds` is the path list, not the --seeds count.
                emit_query("neighborhood", {**query_opts, "seeds": args},
                           with_db(cfg, lambda db: neighborhood(db, args, scoped_opts)))
            elif command == "route":
                emit_query("route", {"from": a0, "to": a1, **query_opts},
                           with_db(cfg, lambda db: route(db, a0 if a0 is not UNDEF else None,
                                                         a1 if a1 is not UNDEF else None, scoped_opts)))
            elif command == "path":
                max_hops = coalesce(None if query_opts["depth"] is UNDEF else query_opts["depth"], 6)
                emit_query("path", {"from": a0, "to": a1, "maxHops": max_hops},
                           with_db(cfg, lambda db: find_path(db, a0, a1, {"maxHops": max_hops})))
            elif command == "keywords":
                emit(with_db(cfg, lambda db: list_keywords(db, a0, query_opts)))
            elif command == "projects":
                from . import projects as PJ
                if a0 == "backfill":
                    apply_file = _flag(flags, "apply")
                    if apply_file is not UNDEF and apply_file is not None:
                        emit(PJ.apply_plan(cfg, apply_file))
                    else:
                        plan = with_db(cfg, lambda db: PJ.backfill_plan(db, cfg))
                        out_file = _flag(flags, "out")
                        if out_file is not UNDEF and out_file is not None:
                            import json as _json
                            with open(out_file, "w", encoding="utf-8") as fh:
                                _json.dump(plan, fh, indent=2, ensure_ascii=False)
                                fh.write("\n")
                            emit({k: v for k, v in plan.items() if k != "notes"} | {"written": out_file})
                        else:
                            emit(plan)
                else:
                    emit(with_db(cfg, lambda db: PJ.listing(db, cfg)))
            elif command == "tags":
                emit(with_db(cfg, lambda db: list_tags(db, a0, query_opts)))
            elif command == "area":
                emit(with_db(cfg, lambda db: list_area(db, a0, query_opts)))
            elif command == "recent":
                emit(with_db(cfg, lambda db: list_recent(db, query_opts)))
            elif command == "read":
                note = with_db(cfg, lambda db: read_note(db, cfg, a0, query_opts))
                emit(note)
                if isinstance(note, dict) and note.get("path") and "error" not in note:
                    # Implicit feedback: opening a returned note, tied to the query that returned it.
                    from .querylog import record_read
                    qid = _flag(flags, "query-id")
                    record_read(cfg, note["path"], query_opts["section"] if query_opts["section"] is not UNDEF else None,
                                qid if isinstance(qid, str) else "")
            elif command == "capture":
                emit_capture("capture", capture_note(cfg, _undef_to_none(capture_input(flags, args))))
            elif command == "memory":
                inp = capture_input(flags, args)
                inp.update({
                    "decision": coalesce(flags.get("decision"), joined),
                    "why": _flag(flags, "why"),
                    "howToApply": coalesce(flags.get("how-to-apply"), flags.get("apply")),
                    "alternatives": _flag(flags, "alternatives"),
                    "evidence": _flag(flags, "evidence"),
                })
                emit_capture("memory", capture_memory(cfg, _undef_to_none(inp)))
            elif command in ("trouble", "troubleshooting"):
                inp = capture_input(flags, args)
                inp.update({
                    "symptom": coalesce(flags.get("symptom"), joined),
                    "rootCause": coalesce(flags.get("root-cause"), flags.get("cause")),
                    "fix": _flag(flags, "fix"),
                    "prevention": _flag(flags, "prevention"),
                    "tried": _flag(flags, "tried"),
                    "environment": _flag(flags, "environment"),
                })
                emit_capture("trouble", capture_troubleshooting(cfg, _undef_to_none(inp)))
            elif command in ("log", "daily"):
                emit_capture("log", append_daily_log(cfg, coalesce(flags.get("entry"), joined), _undef_to_none({
                    "date": _flag(flags, "date"),
                    "time": _flag(flags, "time"),
                    "section": _flag(flags, "section"),
                    "tags": split_list(flags.get("tags")),
                    "links": split_list(flags.get("links")),
                })))
            elif command == "link":
                emit(link_notes(cfg, a0, parse_link_flags(flags, args[1:]), replace=truthy(flags.get("replace")),
                                backlink=flags.get("backlink") != "false",
                                allow_dangling=truthy(flags.get("allow-dangling"))))
            elif command == "unlink":
                from .capture import unlink_note
                emit(unlink_note(cfg, a0, args[1:]))
            elif command == "meta":
                from .meta import meta_note

                def listed(key):
                    v = split_list(flags.get(key))
                    return [] if v is UNDEF else v
                emit(meta_note(cfg, a0, listed("add-keywords"), listed("remove-keywords"),
                               listed("add-tags"), listed("remove-tags")))
            elif command in ("tree", "schema", "sql", "edit"):
                emit(_inspection_or_edit(cfg, command, flags, args, joined))
            elif command == "index":
                import os
                if not os.path.isdir(cfg["vault"]):
                    # A misconfigured vault path must be an error, not an "indexed 0" that a
                    # --full run would turn into an emptied index (R-MON-009, R-APP-004).
                    emit_error(ValueError(f"Vault not found: {cfg['vault']} is not a directory. "
                                          "Check `vault` in the configuration or pass --vault."))
                paths = split_list(flags.get("paths"))
                emit(index_vault(cfg, full=truthy(flags.get("full")), paths=None if paths is UNDEF else paths))
            elif command == "feedback":
                from . import querylog as QL
                if a0 == "backfill-captures":
                    emit(QL.backfill_captures(cfg))
                elif a0 in ("stats", "recent"):
                    days = int(_num_or_none(flags, "days") or 7)
                    tests = truthy(flags.get("include-tests"))
                    emit(QL.stats(cfg, days, _flag(flags, "by") or "retrieval", tests) if a0 == "stats"
                         else QL.recent(cfg, int(_num_or_none(flags, "limit") or 50), days, tests))
                else:
                    useful = flags.get("useful")
                    useful = useful if isinstance(useful, list) else ([] if useful in (None, UNDEF, True) else [useful])
                    useful = [u for x in useful for u in str(x).split(",") if u.strip()]
                    try:
                        emit(QL.feedback(cfg, a0 if isinstance(a0, str) else "", useful, truthy(flags.get("none")),
                                         _flag(flags, "note") or "", _flag(flags, "question") or "",
                                         absent=truthy(flags.get("absent"))))
                    except QL.FeedbackError as err:
                        emit_error(err)
            elif command == "proposals":
                from . import proposals as PR

                def many(key):
                    v = flags.get(key)
                    return v if isinstance(v, list) else ([] if v in (None, UNDEF) else [v])
                def opt(key):
                    # The ledger is written with json.dumps, which cannot serialize UNDEF:
                    # an absent flag must reach it as None.
                    v = _flag(flags, key)
                    return None if v is UNDEF else v
                actor = _ENV.get("SPECITOUT_ACTOR") or None
                op = a0 if isinstance(a0, str) else "list"
                pid = None if a1 is UNDEF else a1
                if op == "add":
                    emit(PR.add(cfg, opt("title"), opt("area"), opt("proposal"),
                                many("evidence"), many("query-id"), opt("impact"), opt("id"), actor))
                elif op == "status":
                    emit(PR.set_status(cfg, pid, opt("set"), opt("note"), actor))
                elif op == "assess":
                    emit(PR.assess(cfg, opt("summary"), _num_or_none(flags, "queries"),
                                   _num_or_none(flags, "useful"), _num_or_none(flags, "weak"), opt("source"), actor))
                elif op == "show":
                    emit(PR.show(cfg, pid))
                elif op == "runs":
                    emit(PR.runs(cfg, int(_num_or_none(flags, "limit") or 20)))
                else:
                    emit(PR.listing(cfg, opt("status"), opt("area")))
            elif command == "vectors":
                emit(_vectors_command(cfg, a0, flags))
            elif command == "enrich":
                emit(_enrich_command(cfg, a0, flags))
            elif command in ("move", "delete", "merge", "relink", "supersessions", "inbox", "terms"):
                emit(_organize_command(cfg, command, flags, list(args)))
            elif command == "superseded":
                from .staleness import FINDING_TYPES, backfill
                t = _flag(flags, "types")
                types = "all" if t == "all" else (tuple(x.strip() for x in str(t).split(",") if x.strip())
                                                  if t not in (UNDEF, None, True) else FINDING_TYPES)
                emit(backfill(cfg, apply=truthy(flags.get("apply")), types=types))
            elif command == "stats":
                emit(with_db(cfg, stats))
            elif command == "doctor":
                emit(with_db(cfg, lambda db: doctor(db, {**query_opts, "inboxDir": cfg.get("inboxDir"), "_cfg": cfg})))
            elif command == "curation":
                from .curation import curation_report
                days = _num_flag(flags, "days")
                from .vectors import similar_unlinked
                rep = curation_report(cfg, days=7 if days is UNDEF else int(days),
                                      limit=15 if query_opts["limit"] is UNDEF else int(query_opts["limit"]),
                                      include_serve=truthy(flags.get("include-serve")),
                                      include_tests=truthy(flags.get("include-tests")),
                                      include_compare=truthy(flags.get("include-compare")))
                if isinstance(rep, dict):
                    rep["similar_unlinked"] = similar_unlinked(cfg)   # R-VAULT-047
                emit(rep)
            elif command == "session-check":
                emit(with_db(cfg, lambda db: session_check(db, {"dailyDir": cfg["dailyDir"]})))
            elif command == "vocab":
                emit({
                    "relations": {rel: {"weight": m["weight"], "inverse": m["inverse"], "group": m["kind"]}
                                  for rel, m in RELATIONS.items()},
                    "groups": rel_groups(),
                    "note_types": NOTE_TYPES,
                })
            elif command == "config":
                emit(init_config(force=truthy(flags.get("force"))) if truthy(flags.get("init")) else dict(cfg))
            elif command == "watch":
                from .watch import watch_vault
                deb = flags.get("debounce")
                watch_vault(cfg, debounce_ms=to_number(deb) if deb is not None else None)
            elif command == "serve":
                from .server import start_server
                start_server(cfg, port=cfg["port"], host=flags.get("host"))
            else:
                emit_error(ValueError(f"Unknown command: {command}. Run `vg help` for the list."))
        except _Exit:
            raise
        except Exception as err:
            emit_error(err)
    except _Exit as ex:
        return ex.code
    return state["code"]
