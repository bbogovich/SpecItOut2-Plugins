---
title: "Architecture: SIO-Vault knowledge vault"
spec_version: 0.2.0
status: draft
updated: 2026-11-29
page_id: ARCH.VAULT
---

# Architecture: SIO-Vault knowledge vault

Eight modules under `runtime/specitout/vault/` and `SIO-Vault/`. The CLI (A-VAULT-1) dispatches to the query
engine (A-VAULT-3) for reads and to the write path (A-VAULT-4) for writes; both rest on the graph index
(A-VAULT-2), and both use the vector layer (A-VAULT-5) when an embedder is installed. Every query is
recorded by the query log and telemetry (A-VAULT-6). The session integration (A-VAULT-7) puts the vault in
front of each Claude Code session; the HTTP server and watcher (A-VAULT-8) are the long-running processes.
The diagram is generated from the elements' `uses` clauses.

```mermaid
flowchart LR
  A_DOCS_1["Documents tool command line<br/><small>A-DOCS-1 · module</small>"]
  A_DOCS_2["Item engine<br/><small>A-DOCS-2 · module</small>"]
  A_DOCS_3["Site compiler and checker<br/><small>A-DOCS-3 · module</small>"]
  A_DOCS_4["Tier graph<br/><small>A-DOCS-4 · module</small>"]
  A_DOCS_5["Page-plan site<br/><small>A-DOCS-5 · module</small>"]
  A_DOCS_6["Specification client<br/><small>A-DOCS-6 · module</small>"]
  A_DOCS_7["Docs-page client<br/><small>A-DOCS-7 · module</small>"]
  A_ISSUE_1["Issue command line<br/><small>A-ISSUE-1 · module</small>"]
  A_ISSUE_10["Forge choice and migration<br/><small>A-ISSUE-10 · module</small>"]
  A_ISSUE_11["Commit indicator<br/><small>A-ISSUE-11 · module</small>"]
  A_ISSUE_12["Issue HTTP server<br/><small>A-ISSUE-12 · module</small>"]
  A_ISSUE_13["Prototype issue shim<br/><small>A-ISSUE-13 · module</small>"]
  A_ISSUE_2["Issue operations<br/><small>A-ISSUE-2 · module</small>"]
  A_ISSUE_3["Issue model and rules<br/><small>A-ISSUE-3 · module</small>"]
  A_ISSUE_4["Issues branch store<br/><small>A-ISSUE-4 · module</small>"]
  A_ISSUE_5["Issue index<br/><small>A-ISSUE-5 · module</small>"]
  A_ISSUE_6["Project resolver<br/><small>A-ISSUE-6 · module</small>"]
  A_ISSUE_7["Work queue logic<br/><small>A-ISSUE-7 · module</small>"]
  A_ISSUE_8["Forge clients<br/><small>A-ISSUE-8 · module</small>"]
  A_ISSUE_9["Two-way sync engine<br/><small>A-ISSUE-9 · module</small>"]
  A_LIFE_1["Lifecycle CLI<br/><small>A-LIFE-1 · module</small>"]
  A_LIFE_2["Template engine and catalogue<br/><small>A-LIFE-2 · module</small>"]
  A_LIFE_3["Stage steps<br/><small>A-LIFE-3 · module</small>"]
  A_LIFE_4["Prototype reader<br/><small>A-LIFE-4 · module</small>"]
  A_LIFE_5["Skill and agent sources<br/><small>A-LIFE-5 · module</small>"]
  A_LIFE_6["Host integration and routing<br/><small>A-LIFE-6 · module</small>"]
  A_LIFE_7["Pages publisher<br/><small>A-LIFE-7 · module</small>"]
  A_PLUG_1["Release builder<br/><small>A-PLUG-1 · module</small>"]
  A_PLUG_2["Plugin build steps<br/><small>A-PLUG-2 · module</small>"]
  A_PLUG_3["Launchers<br/><small>A-PLUG-3 · module</small>"]
  A_PLUG_4["Policy guard<br/><small>A-PLUG-4 · module</small>"]
  A_PLUG_5["Delegation runner<br/><small>A-PLUG-5 · module</small>"]
  A_PLUG_6["Cost recorder<br/><small>A-PLUG-6 · module</small>"]
  A_PLUG_7["OpenCode installer<br/><small>A-PLUG-7 · module</small>"]
  A_PLUG_8["Client command line<br/><small>A-PLUG-8 · module</small>"]
  A_REF_1["sio-ref library client<br/><small>A-REF-1 · module</small>"]
  A_VAULT_1["sio-vault command-line client<br/><small>A-VAULT-1 · module</small>"]
  A_VAULT_2["Graph index and indexer<br/><small>A-VAULT-2 · module</small>"]
  A_VAULT_3["Query engine<br/><small>A-VAULT-3 · module</small>"]
  A_VAULT_4["Write path<br/><small>A-VAULT-4 · module</small>"]
  A_VAULT_5["Vector layer, embedder and enrichment<br/><small>A-VAULT-5 · module</small>"]
  A_VAULT_6["Query log, telemetry and curation<br/><small>A-VAULT-6 · module</small>"]
  A_VAULT_7["Session integration<br/><small>A-VAULT-7 · module</small>"]
  A_VAULT_8["HTTP server and watcher<br/><small>A-VAULT-8 · module</small>"]
  A_VIBE_1["Prototype command module (scripts/vibe.py)<br/><small>A-VIBE-1 · module</small>"]
  A_VIBE_2["vio dispatcher (bin/vio)<br/><small>A-VIBE-2 · module</small>"]
  A_VIBE_3["VibeItOut hooks<br/><small>A-VIBE-3 · module</small>"]
  A_VIBE_4["Skills and agents sources<br/><small>A-VIBE-4 · module</small>"]
  A_VIBE_5["VibeItOut policies<br/><small>A-VIBE-5 · module</small>"]
  A_DOCS_1 -->|"read, change and replay items"| A_DOCS_2
  A_DOCS_1 -->|"build and check the site"| A_DOCS_3
  A_DOCS_1 -->|"pins, suspects and prerequisite order"| A_DOCS_4
  A_DOCS_3 -->|"item states, replay and states at a vers"| A_DOCS_2
  A_DOCS_3 -->|"tiers built from page plans"| A_DOCS_5
  A_DOCS_3 -->|"upstream items for citation checks"| A_DOCS_4
  A_DOCS_4 -->|"load upstream tiers and replay items to "| A_DOCS_2
  A_DOCS_5 -->|"the tier's items and their states"| A_DOCS_2
  A_DOCS_7 -->|"front-matter and fenced-code parsing"| A_DOCS_6
  A_ISSUE_1 -->|"every `issues` and `notes` command is on"| A_ISSUE_2
  A_ISSUE_1 -->|"`issues forge` and `issues migrate`"| A_ISSUE_10
  A_ISSUE_10 -->|"numbers taken, creation"| A_ISSUE_8
  A_ISSUE_10 -->|"baselines and the sync after migration"| A_ISSUE_9
  A_ISSUE_10 -->|"remote detection"| A_ISSUE_6
  A_ISSUE_12 -->|"every route is one issue operation"| A_ISSUE_2
  A_ISSUE_13 -->|"wraps `project.resolve`"| A_ISSUE_6
  A_ISSUE_13 -->|"then runs `sio.main()`"| A_ISSUE_1
  A_ISSUE_2 -->|"validation and the lifecycle rules"| A_ISSUE_3
  A_ISSUE_2 -->|"reads and locked writes on the branch"| A_ISSUE_4
  A_ISSUE_2 -->|"summaries and filters"| A_ISSUE_5
  A_ISSUE_2 -->|"queue vocabulary, gates and derived stat"| A_ISSUE_7
  A_ISSUE_2 -->|"pushing after a write, and two-way sync"| A_ISSUE_9
  A_ISSUE_2 -->|"creation on the forge and label checks"| A_ISSUE_8
  A_ISSUE_2 -->|"the commit indicator"| A_ISSUE_11
  A_ISSUE_4 -->|"the queue file's key order"| A_ISSUE_7
  A_ISSUE_6 -->|"`git rev-parse` and `git config` through"| A_ISSUE_4
  A_ISSUE_9 -->|"forge reads and writes"| A_ISSUE_8
  A_ISSUE_9 -->|"the rules a forge change must pass"| A_ISSUE_3
  A_ISSUE_9 -->|"locked merges and commits"| A_ISSUE_4
  A_LIFE_1 -->|"template matching, rendering and merging"| A_LIFE_2
  A_LIFE_3 -->|"project discovery, `env` and `sio-docs` "| A_LIFE_1
  A_LIFE_4 -->|"project discovery and `env`"| A_LIFE_1
  A_PLUG_1 -->|"each plugin's build step, run inside its"| A_PLUG_2
  A_PLUG_2 -->|"`scripts/policy.py audit` in the SpecItO"| A_PLUG_4
  A_PLUG_2 -->|"the staged launchers they smoke-test"| A_PLUG_3
  A_PLUG_3 -->|"`sio-policy`"| A_PLUG_4
  A_PLUG_3 -->|"`sio-delegate`"| A_PLUG_5
  A_PLUG_3 -->|"`sio-cost`"| A_PLUG_6
  A_PLUG_3 -->|"the `*-opencode` launchers"| A_PLUG_7
  A_PLUG_3 -->|"every `sio` command not handled by a scr"| A_PLUG_8
  A_PLUG_5 -->|"the configuration reader, project root a"| A_PLUG_6
  A_PLUG_6 -->|"`bin/sio issues comment` for `--comment`"| A_PLUG_8
  A_PLUG_8 -->|"reached through `sio` (SpecItOut) and `v"| A_PLUG_3
  A_VAULT_1 -->|"every read command"| A_VAULT_3
  A_VAULT_1 -->|"every write command"| A_VAULT_4
  A_VAULT_1 -->|"`vectors` and `enrich`"| A_VAULT_5
  A_VAULT_1 -->|"query ids, the query log and the events "| A_VAULT_6
  A_VAULT_1 -->|"`serve` and `watch`"| A_VAULT_8
  A_VAULT_2 -->|"chunk and embed each note it indexes"| A_VAULT_5
  A_VAULT_3 -->|"a read-only connection to the index"| A_VAULT_2
  A_VAULT_3 -->|"the vector list, the thresholds and the "| A_VAULT_5
  A_VAULT_4 -->|"re-index what was written"| A_VAULT_2
  A_VAULT_4 -->|"the near-copy check `write_check` and th"| A_VAULT_5
  A_VAULT_6 -->|"the index, read-only, for the curation r"| A_VAULT_2
  A_VAULT_6 -->|"`similar_unlinked` for the curation repo"| A_VAULT_5
  A_VAULT_7 -->|"`stats`, `vectors status`, `enrich statu"| A_VAULT_1
  A_VAULT_8 -->|"the served reads"| A_VAULT_3
  A_VAULT_8 -->|"the served writes"| A_VAULT_4
  A_VAULT_8 -->|"events of served queries, tagged `via: '"| A_VAULT_6
  A_VAULT_8 -->|"the watcher's re-index"| A_VAULT_2
  A_VIBE_2 -->|"`run`, `commit`, `health`, `graduate`, `"| A_VIBE_1
  A_VIBE_3 -->|"`scripts/vibe.py hook session-start|pre-"| A_VIBE_1
  A_VIBE_4 -->|"the commands the skills and agents run"| A_VIBE_1
  A_VIBE_4 -->|"the policies each skill and agent loads "| A_VIBE_5
```

#### A-VAULT-1 — sio-vault command-line client

The command-line client that agents, hooks, skills and the developer call. Every command is one short-lived
process that loads the configuration (`runtime/specitout/config.py`), selects the index store, runs one
operation and prints one JSON object.

Migrated from A-VAULT-1 of the earlier specification (SRC-17); the command is now `sio-vault`, with `vg` kept
as an alias.

**Level.** module · **Realizes.** F-VAULT-2, F-VAULT-3, F-VAULT-5, F-VAULT-6, F-VAULT-9 · **Decisions.** ADR-VAULT-1

| | Statement |
|---|---|
| P1 | provides: `sio-vault <command>` (alias `vg`; `python3 -m specitout.vault`), one JSON object per run — `runtime/specitout/vault/cli.py` `main` |
| P2 | provides: the flag parser `parse_argv` and the write-flag check `unknown_write_flag` (`WRITE_FLAGS`) |
| P3 | provides: the dispatch of `config`, `vocab`, `vectors`, `enrich`, `feedback`, `proposals`, `projects`, `superseded` and the curation commands |
| U1 | uses A-VAULT-3 — every read command |
| U2 | uses A-VAULT-4 — every write command |
| U3 | uses A-VAULT-5 — `vectors` and `enrich` |
| U4 | uses A-VAULT-6 — query ids, the query log and the events written after each command |
| U5 | uses A-VAULT-8 — `serve` and `watch` |
| K1 | The CLI MUST print nothing on stdout but the command's JSON; progress and warnings go to stderr. |
| K2 | The CLI MUST use only the Python standard library. |
| K3 | The CLI MUST record and publish a command's events only after its output is written. |

---

#### A-VAULT-2 — Graph index and indexer

The derived graph index and the code that builds it. It is a cache with a schema, not a source of truth.

Migrated from A-VAULT-2 of the earlier specification (SRC-17), extended with the PostgreSQL store.

**Level.** module · **Realizes.** F-VAULT-2, F-VAULT-7, F-VAULT-10 · **Decisions.** ADR-VAULT-1

| | Statement |
|---|---|
| P1 | provides: `index_vault(cfg, full, paths)` — the incremental and full index (`runtime/specitout/vault/indexer.py`) |
| P2 | provides: `open_db` and the `Db` interface (`all`, `get`, `run`, `run_named`, `exec`, `transaction`) over SQLite (`db.py`) or PostgreSQL (`pgstore.py` on `pgwire.py`), chosen by `configure_store` |
| P3 | provides: `parse_note`, `serialize_frontmatter`, `extract_tags`, `extract_keywords` (`frontmatter.py`) and the closed vocabulary `RELATIONS`, `NOTE_TYPES`, `CONFIDENCE`, `is_hub` (`semantics.py`) |
| P4 | provides: `note_projects`, `write_index` and the inventory readers (`projects.py`) |
| U1 | uses A-VAULT-5 — chunk and embed each note it indexes |
| D1 | owns: M-VAULT-1 and M-VAULT-2 (tables `nodes`, `edges`, `tags`, `keywords`, `projects`, `issues`, `meta`, `node_fts`) |
| K1 | Readers MUST proceed during a write (SQLite WAL); a writer waits up to 5 s for the lock. |
| K2 | The index MUST be rebuildable from the notes at any time. |
| K3 | One note that fails to index MUST NOT stop the index. |

---

#### A-VAULT-3 — Query engine

Search, expansion, paths and routes, reading and the health reports. Every constant here (hop decay, context
defaults, windows, boosts) records the measurement that set it in a code comment.

**Level.** module · **Realizes.** F-VAULT-3, F-VAULT-4, F-VAULT-9 · **Decisions.** ADR-VAULT-3

| | Statement |
|---|---|
| P1 | provides: `search`, `search_signal`, `recency_search`, `context`, `neighborhood`, `find_path`, `route` (`runtime/specitout/vault/query.py`) |
| P2 | provides: `read_note`, `node_detail`, `list_tags`, `list_keywords`, `list_area`, `list_recent`, `stats`, `doctor`, `session_check`, `resolve_path` |
| P3 | provides: `brief_context` and `wants_brief` (`brief.py`) |
| P4 | provides: `tree`, `schema`, `run_sql` (`inspection.py`) |
| U1 | uses A-VAULT-2 — a read-only connection to the index |
| U2 | uses A-VAULT-5 — the vector list, the thresholds and the reranker |
| K1 | The query engine MUST open the index read-only. |
| K2 | The query engine MUST order its results deterministically: scores rounded to three decimals, ties broken by path collation. |
| K3 | The query engine MUST apply scope inside the candidate query, not after it. |

---

#### A-VAULT-4 — Write path

Every command that changes a note goes through these functions, so the read-only guard, the link checks and
the reindex cannot be skipped.

**Level.** module · **Realizes.** F-VAULT-5, F-VAULT-6, F-VAULT-7

| | Statement |
|---|---|
| P1 | provides: `capture_note`, `capture_memory`, `capture_troubleshooting`, `append_daily_log` (`runtime/specitout/vault/capture.py`) |
| P2 | provides: `link_notes`, `unlink_note`, `check_link_targets` (`capture.py`); `edit_note` (`edit.py`); `meta_note` (`meta.py`) |
| P3 | provides: `move_note`, `delete_note`, `merge_notes`, `relink`, `supersessions`, `inbox`, `terms`, `rename_term`, `declare` (`organize.py`) |
| P4 | provides: `mark_superseded`, `backfill` (`staleness.py`); `backfill_plan`, `apply_plan`, `infer_from_cwd` (`projects.py`) |
| U1 | uses A-VAULT-2 — re-index what was written |
| U2 | uses A-VAULT-5 — the near-copy check `write_check` and the detached key generation `spawn_auto` |
| K1 | The write path MUST check every path it writes against `readOnlyPrefixes` first (`_assert_writable`). |
| K2 | The write path MUST validate links (vocabulary, strong `relates-to`, targets) before writing anything. |
| K3 | The write path MUST index what it wrote before returning. |

---

#### A-VAULT-5 — Vector layer, embedder and enrichment

Everything that needs a model: chunk vectors, the near-copy check, the similar-pairs report, the reranker and
the enrichment keys. The client side is standard library; the models run in separate processes.

**Level.** module · **Realizes.** F-VAULT-4, F-VAULT-5 · **Decisions.** ADR-VAULT-2

| | Statement |
|---|---|
| P1 | provides: `chunk_note`, `write_chunks`, `backfill`, `check_model`, `status`, `thresholds`, `query_prefix` (`runtime/specitout/vault/vectors.py`) |
| P2 | provides: `Embedder` — the embedder process client (`embed`, `search`, `pairs`, `rerank`) — and `reranker` |
| P3 | provides: `write_check`, `similar_to_draft`, `similar_unlinked` |
| P4 | provides: `enrich.run`, `enrich.status`, `enrich.spawn_auto` and the prompt `enrich_prompt.md` |
| P5 | provides: the embedders `SIO-Vault/native/vg-embed/main.swift` (macOS, Accelerate) and `SIO-Vault/native/vg-embed-py/vg_embed.py` (Linux, onnxruntime), installed by `SIO-Vault/scripts/setup_embedder.sh` |
| D1 | owns: M-VAULT-4 (`chunks`, `note_vectors`) and M-VAULT-6 (the key file) |
| K1 | The vector layer MUST NOT import a model library; embedding and vector scans run in the `vg-embed` process. |
| K2 | An unavailable embedder MUST degrade retrieval to full text and MUST NOT fail a command. |
| K3 | Note text MUST be sent only to a model server on this machine unless `enrichment.allowRemote` is true. |

---

#### A-VAULT-6 — Query log, telemetry and curation

What was asked, what came back, what helped, and what the curator should do about it.

Migrated from A-VAULT-3 (telemetry writer) of the earlier specification (SRC-17), extended with the query-log
database and the ledger.

**Level.** module · **Realizes.** F-VAULT-8 · **Decisions.** ADR-VAULT-4

| | Statement |
|---|---|
| P1 | provides: `record`, `feedback`, `record_read`, `record_capture`, `stats`, `recent`, `backfill_captures` (`runtime/specitout/vault/querylog.py`) |
| P2 | provides: `publish_event`, `query_event`, `note_created_event`, `collect_results`, `collect_match` (`telemetry.py`) |
| P3 | provides: `curation_report` (`curation.py`) and the proposals ledger `add`, `set_status`, `assess`, `listing`, `show`, `runs` (`proposals.py`) |
| U1 | uses A-VAULT-2 — the index, read-only, for the curation report |
| U2 | uses A-VAULT-5 — `similar_unlinked` for the curation report |
| D1 | owns: M-VAULT-5 (`~/.specitout/vault-log.sqlite`), the daily event logs `vault-YYYY-MM-DD.jsonl` and the ledger `proposals.jsonl` |
| K1 | Logging and publishing MUST never raise into, print during or delay a command. |
| K2 | Each event line MUST be appended with a single `O_APPEND` write. |

---

#### A-VAULT-7 — Session integration

What puts the vault in front of every Claude Code session: the hooks, the policies they inject, and the
skills and agents that act on them.

**Level.** module · **Realizes.** F-VAULT-1

| | Statement |
|---|---|
| P1 | provides: the `SessionStart` and `Stop` hooks (`SIO-Vault/hooks/hooks.json`, `SIO-Vault/scripts/vault_hook.py`) and the plain `context` mode for other hosts |
| P2 | provides: `vault-policy` and the policies `SIO-Vault/policies/vault-retrieval.md` and `vault-capture.md` |
| P3 | provides: the skills `vault-query`, `vault-capture`, `vault-maintain` and the agents `vault-librarian`, `vault-scribe`, `vault-curator` |
| P4 | provides: the launchers `SIO-Vault/bin/sio-vault`, `vg` and `sio-ref` through `bin/_py.sh` |
| U1 | uses A-VAULT-1 — `stats`, `vectors status`, `enrich status`, `session-check`, `vectors sync`, `enrich --auto` |
| K1 | A hook MUST exit 0 on every path. |
| K2 | Skills and agents MUST reach the vault only through `sio-vault`. |

---

#### A-VAULT-8 — HTTP server and watcher

The long-running processes: the HTTP API the desktop app uses, and the watcher that keeps the index current
while notes change.

**Level.** module · **Realizes.** F-VAULT-10

| | Statement |
|---|---|
| P1 | provides: `start_server(cfg, port, host)` — the loopback HTTP API (`runtime/specitout/vault/server.py`) |
| P2 | provides: `watch_vault(cfg, debounce_ms)` — the polling watcher (`watch.py`) |
| U1 | uses A-VAULT-3 — the served reads |
| U2 | uses A-VAULT-4 — the served writes |
| U3 | uses A-VAULT-6 — events of served queries, tagged `via: "serve"` |
| U4 | uses A-VAULT-2 — the watcher's re-index |
| K1 | The server MUST bind 127.0.0.1 unless `--host` names another address. |
| K2 | The server and the watcher MUST keep stdout to their JSON event lines. |

## Stored entities

#### M-VAULT-1 — Note

A note is one Markdown file in the vault (row `nodes`). Its front matter is parsed into these fields; the body
goes to the full-text table `node_fts` (title, tags, headings, body).

Migrated from M-VAULT-1 of the earlier specification (SRC-17).

| | Statement |
|---|---|
| F1 | path: string · key — vault-relative path; the identity of the note |
| F2 | title: string — `title`, else the file name without `.md` |
| F3 | type: NoteType — one of the eleven note types; anything else is stored empty |
| F4 | area: string — the first folder of the path; empty at the vault root |
| F5 | projects: list of slug — from `projects:`, the legacy `project:` or the folder; `project` holds the first |
| F6 | status: enum(active&#124;draft&#124;superseded&#124;wrong) — default active; an unknown value becomes active |
| F7 | confidence: Confidence — default derived (M-VAULT-3) |
| F8 | source: string · optional — where the fact came from |
| F9 | tags, keywords: list of string — lower-cased; keywords include the tags `KEYWORDS.md` declares |
| F10 | summary: string — the first line of the body that is not a heading, quote, rule or wikilink, at most 220 characters |
| F11 | word_count: integer |
| F12 | created: string · optional — the front-matter date |
| F13 | updated_at: timestamp — the file's modification time |
| F14 | content_hash: string — the first 16 hexadecimal digits of the SHA-1 of the file |
| R1 | links: → M-VAULT-2 (0..*) — typed links from front matter and untyped body wikilinks |
| R2 | chunks: → M-VAULT-4 (0..*) — none for a hub |
| I1 | `path` MUST be unique in the index. |
| I2 | The front-matter `updated` is not indexed; ranking uses the file's modification time. |
| I3 | An invalid field value MUST fall back to its default rather than fail the index. |

---

#### M-VAULT-2 — Link

A typed, weighted, directed edge between two notes (row `edges`). One `rel` list produces one edge per relation.

Migrated from M-VAULT-2 of the earlier specification (SRC-17).

| | Statement |
|---|---|
| F1 | src_path: path · key — the note the link is written in |
| F2 | dst_path: path · key — resolved from a note name, a path or a wikilink (R-VAULT-004) |
| F3 | rel: Relation · key — closed vocabulary (`sio-vault vocab`); absent → `relates-to` |
| F4 | weight: float — 0–1, clamped; a non-numeric value becomes 0.3 |
| F5 | link_text: string — a wikilink's alias |
| F6 | is_embed: boolean — an `![[…]]` embed |
| F7 | annotated: boolean — written in front matter (typed) rather than a body wikilink |
| F8 | note: string · optional — why the link exists |
| R1 | to: → M-VAULT-1 (0..1) — the target note; none for a dangling link |
| I1 | A relation outside the vocabulary MUST be stored as `relates-to`. |
| I2 | A link written by a capture, `link` or `edit` with weight 0.5 or more MUST have its inverse written into the target's front matter. |
| I3 | A dangling link MUST be kept, recorded as a `dangling-link` issue. |

---

#### M-VAULT-3 — Confidence

How sure the writer was. The weight multiplies the note's search score (R-VAULT-007).

Migrated from M-VAULT-3 of the earlier specification (SRC-17).

| | Statement |
|---|---|
| E1 | verified = 1.00 — it was run and observed |
| E2 | documented = 0.85 — an authoritative source says so |
| E3 | derived = 0.65 — it was reasoned out (the default) |
| E4 | observed = 0.60 — seen once, not reproduced |
| E5 | assumed = 0.35 — unconfirmed |
| I1 | An unknown value MUST score as derived. |

---

#### M-VAULT-4 — Chunk

One heading-level section of a note, prefixed with the note's title and keywords (table `chunks`), and the
per-note mean vector (table `note_vectors`).

| | Statement |
|---|---|
| F1 | path: path · key — the note |
| F2 | idx: integer · key — the chunk's position in the note |
| F3 | heading: string — the section heading; enrichment-key chunks carry an invisible marker heading, reported as empty |
| F4 | hash: string — the first 16 hexadecimal digits of the SHA-1 of the chunk text |
| F5 | vec: float32 vector · optional — little-endian bytes in SQLite, `vector` in PostgreSQL; empty until embedded |
| R1 | note: → M-VAULT-1 (1) |
| I1 | A chunk whose hash is unchanged MUST keep its vector. |
| I2 | The note vector (`note_vectors.vec`) MUST be the normalised mean of the note's non-key chunk vectors. |
| I3 | The index's `embed_model` and `embed_dim` MUST name the model every stored vector came from. |

---

#### M-VAULT-5 — Query transaction

The query log (`~/.specitout/vault-log.sqlite`): what each query returned and what the agent then reported,
read and captured.

| | Statement |
|---|---|
| F1 | queries: id · key, ts, command, query, args, keyword, retrieval, match_mode, ranking, store, returned, best_similarity, weak_match, duration_ms, session, actor, error — one query transaction |
| F2 | query_results: query_id · key, path · key, rank, role (match&#124;context), section, score, similarity, depth, via_rel — every returned note |
| F3 | feedback: id, query_id, ts, returned, useful (JSON list), useful_count, none, absent, note, actor, question — one report |
| F4 | reads: id, ts, session, path, section, query_id, rank, role, how (explicit&#124;session&#124;empty), actor — one `read` |
| F5 | captures: id, ts, session, command, path, actor — one created note |
| R1 | results, feedback: → queries (0..*), deleted with their query |
| I1 | The tables MUST live in their own database (`logDb`), never in the index. |
| I2 | Rows of actors whose name starts with `test` MUST be recorded but left out of reports by default. |

---

#### M-VAULT-6 — Enrichment key record

One line of the enrichment key file (`<index>-keys.jsonl`), appended by `sio-vault enrich`.

| | Statement |
|---|---|
| F1 | path: path · key — the note |
| F2 | hash: string — the note's content hash when the keys were made |
| F3 | model: string — the model that wrote them |
| F4 | summary: string; questions: list (1–5); queries: list (1–3); aliases: list (0–8) |
| F5 | prompt_tokens, completion_tokens, seconds, ts — the cost of the run |
| I1 | The last record for a path MUST win. |
| I2 | A note's keys MUST count as current only while their hash equals the note's content hash. |

## Decisions

#### ADR-VAULT-1 — The vault index is SQLite with FTS5, from the standard library

**Context.** The vault index is a rebuildable cache read by many short-lived processes at once, and the
client keeps to the standard library.

**Decision.** SQLite with FTS5 by default; PostgreSQL as an option for a developer who prefers a server.

**Consequences.** Concurrent readers during writes, no dependency to install, and two full-text dialects
behind one `Db` interface.

Migrated from ADR-1 of the earlier specification (SRC-17), extended with the PostgreSQL option.

**Constrains.** A-VAULT-2, A-VAULT-1

| | Statement |
|---|---|
| D1 | The vault index is SQLite with FTS5, used through the standard-library `sqlite3` module, in WAL mode. |
| D2 | PostgreSQL with pgvector is an optional store behind the same interface, reached by a standard-library protocol client. |
| O1 | rejected: a graph database (Neo4j, Kuzu) — a server or native dependency for a single-user, rebuildable cache |
| O2 | rejected: an in-memory index rebuilt per command — about 2 s per call at a few thousand notes |
| O3 | rejected: a third-party PostgreSQL driver — a dependency the client otherwise avoids |
| C1 | consequence: nothing to install by default; full-text ranking comes from FTS5 bm25; graph traversal is written in Python over the edge table. |
| C2 | consequence: the PostgreSQL store needs its own full-text ranking (`tsvector` with a BM25 re-rank), because `ts_rank` has no inverse document frequency. |

---

#### ADR-VAULT-2 — Embedding runs in a separate process

**Context.** Vectors improve paraphrased questions markedly, but the dependency rule allows no model runtime in
the client.

**Decision.** A separate, optional embedder process, installed by `setup_embedder.sh`.

**Consequences.** Retrieval degrades gracefully; the embedders must stay interchangeable.

Migrated from R-VAULT-027 and R-VAULT-044 of the earlier specification (SRC-17).

**Constrains.** A-VAULT-5

| | Statement |
|---|---|
| D1 | Embedding, vector scans and reranking run in a separate embedder process that the client calls over JSON lines; the client never imports a model library. |
| O1 | rejected: importing a Python model runtime (onnxruntime, numpy) into the client — a dependency tree every command would carry |
| O2 | rejected: an embedding server reached over HTTP — one more process to keep running for every query |
| C1 | consequence: the client runs with no embedder installed, on full text only, and says so. |
| C2 | consequence: each platform needs its own embedder (`vg-embed` in Swift on macOS, a Python one in its own virtual environment on Linux) that must agree on vectors. |

---

#### ADR-VAULT-3 — Full-text seeds rank by bm25, all terms before any term

**Context.** The earlier specification required query-coverage ranking; a measurement on questions written by a
local model, not by whoever tuned the ranking, favoured bm25.

**Decision.** bm25, all terms before any term.

**Consequences.** The coverage score stays available for measurement and its tests still run.

**Constrains.** A-VAULT-3

| | Statement |
|---|---|
| D1 | Full-text seeds rank by bm25, a pass requiring every term first and a pass accepting any term only when the first finds nothing. |
| O1 | rejected: one any-term pass ranked by query coverage — fewer answers in the top five on an independent 131-question set (55 against 69 with vectors), and four to seven times slower; kept as `VG_FTS_RANKING=coverage` |
| C1 | consequence: `match_mode` says which pass answered, and an any-term answer can be flagged weak. |

---

#### ADR-VAULT-4 — The query log lives apart from the index

**Context.** Feedback is only useful accumulated over weeks; the index is disposable and the event logs are
kept for seven days.

**Decision.** A separate query-log database.

**Consequences.** Analyses read the query log; curation still reads the event logs for how notes were reached.

**Constrains.** A-VAULT-6

| | Statement |
|---|---|
| D1 | Query transactions, feedback, reads and captures are kept in their own SQLite database (`~/.specitout/vault-log.sqlite`), apart from the index and from the daily event logs. |
| O1 | rejected: tables in the index — a rebuild, a deleted index or a recreated database container would lose them |
| O2 | rejected: `query_feedback` lines in the daily event log — lost after the retention window and costly to join |
| C1 | consequence: feedback survives index rebuilds and store changes, whichever store holds the index. |
| C2 | consequence: two records of one query exist (the event line and the transaction), joined by `queryId`. |

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
