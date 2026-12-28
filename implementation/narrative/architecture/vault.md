---
title: "SIO-Vault knowledge vault"
impl_version: 0.1.0
status: draft
updated: 2026-12-28
page_id: IMPL.VAULT
---

# SIO-Vault knowledge vault

Realizes **A-VAULT-1 – A-VAULT-8** and the entities **M-VAULT-1 – M-VAULT-6**; implements
R-VAULT-001 – R-VAULT-030. Python sources are in `runtime/specitout/vault/` (package `specitout.vault`,
standard library only); the plugin's own files are in `SIO-Vault/`.

## Modules

| Module | Element | Responsibility |
|---|---|---|
| `cli.py`, `__main__.py` | A-VAULT-1 | Flag parsing, write-flag refusal, command dispatch, query ids, events after output |
| `config.py` (in `runtime/specitout/`) | A-VAULT-1 | Configuration resolution shared with `sio` (R-VAULT-029) |
| `indexer.py` | A-VAULT-2 | Walk, parse, upsert nodes, edges, tags, keywords, projects, issues, full text; chunks via `vectors` |
| `frontmatter.py`, `semantics.py`, `jscompat.py` | A-VAULT-2 | Front-matter subset of YAML, wikilinks, tags; the closed vocabulary; JS-compatible JSON, rounding and collation |
| `db.py`, `pgstore.py`, `pgwire.py` | A-VAULT-2 | SQLite schema and migrations; PostgreSQL translation, full text and vectors; the protocol-3 client |
| `query.py` (façade), `query_util.py`, `query_search.py`, `query_context.py`, `query_graph.py`, `query_read.py` | A-VAULT-3 | `query.py` (75 lines) re-exports every public function and the names its importers use (`STOPWORDS`, the `CONTEXT_*` and `ROUTE_*` constants, `LOG_ONLY`, and the private `_entity_list`, `_passage` and `_hybrid_seeds` that tests and eval scripts reach); the other 43 helpers and constants it once re-exported are imported from their own modules; the leaf holds `with_db`, option and JSON helpers; search holds scope, full-text passes and the vector list; context holds hybrid seeds, rerank, `context`, `neighborhood`; graph holds path and route; read holds inventories, notes, stats, doctor. Imports run one way: util, then search and read, then context and graph |
| `brief.py`, `inspection.py` | A-VAULT-3 | `--brief`; tree, schema, sql |
| `capture.py`, `edit.py`, `meta.py`, `organize.py`, `staleness.py`, `projects.py` | A-VAULT-4 | Every write: capture, links, edit, meta, move, delete, merge, relink, inbox, terms, superseding, projects |
| `vectors.py`, `enrich.py`, `enrich_prompt.md` | A-VAULT-5 | Chunks, the embedder client, thresholds, near-copy check, similar pairs, reranker; enrichment keys |
| `querylog.py`, `telemetry.py`, `curation.py`, `proposals.py` | A-VAULT-6 | Query transactions and feedback (`feedback recent` carries each query's `project` scope, `stats --by project` groups by it); daily event log and publishing; the curation report, which leaves out test, `vg serve` and compare/bench actors (`agent:compare…`, `bench…`) unless `--include-tests`, `--include-serve`, `--include-compare`; the proposals ledger |
| `server.py`, `watch.py` | A-VAULT-8 | `serve` (loopback HTTP) and `watch` (polling re-index) |
| `SIO-Vault/scripts/vault_hook.py`, `hooks/hooks.json`, `policies/`, `skills/`, `agents/`, `bin/` | A-VAULT-7 | Session hooks, policies, skills, agents, launchers |
| `SIO-Vault/native/vg-embed/main.swift`, `native/vg-embed-py/vg_embed.py`, `scripts/setup_embedder.sh` | A-VAULT-5 | The optional embedders and their installer |
| `SIO-Vault/templates/vault-postgres/` | A-VAULT-2 | Docker template for the PostgreSQL store |
| `runtime/eval/` (`make_dataset.py`, `run_eval.py`, `relational_eval.py`, `bootstrap.py`, `perf.py`, `capture_eval.py`, `stage_eval.py`, `project_eval.py` with their shared helper `eval_common.py`, calibration and enrichment helpers; `README.md`) | R-VAULT-028 | Retrieval and capture evaluation: a local-LLM test set built from the private vault, hit@k and MRR runs per method, paired bootstrap, latency. Not shipped in a plugin; its data lives outside the repository (`~/.specitout/eval`). `stage_eval.py` and `project_eval.py` share `eval_common.py` (judge loop with request, retry and qrels handling, `dcg`/`fmt`/`boot`, label and rows writing, report output) and keep their workers, judge prompts, `per_query` and metric lists apart; `enrich_questions.py` stays standalone (standard library only), so it keeps its own copy of the enrichment schema and cleaning. The baseline set (R-VAULT-030.C7–C8, #34): `make_baseline.py` freezes the queries whose latest feedback is useful or `--absent` into `~/.specitout/eval/baseline-<date>.jsonl` (never overwritten); `run_eval.py replay` re-runs them through the CLI as `agent:compare` with logging off and reports top-1 useful, recall@3 and weak-flag precision and recall, `--compare` against an earlier report. `calibrate_thresholds.py --baseline <set> [--write]` (R-VAULT-014.C12, #38) picks the weak-match level with the highest Youden's J on that set (absent = positive, lowest level on a tie) from each query's best chunk similarity under its recorded scope, and stores it in the index only with `--write`. |

## Key symbols

| Symbol | Where | Notes |
|---|---|---|
| `main(argv) -> int` | `cli.py` | `emit` sets exit 2 for an `error` result; `emit_query` adds `queryId`, records the transaction, prints (shaped by `brief_context`), then publishes the event |
| `unknown_write_flag(command, flags)` | `cli.py` | `WRITE_FLAGS` per write command; R-VAULT-003.C7 |
| `load_config(overrides)` | `config.py` | precedence flags → env → file → defaults; `store`, `exclude` normalisation |
| `index_vault(cfg, full, paths, embedder, backfill)` | `indexer.py` | one transaction per note; whole-vault pass removes vanished notes and runs the vector catch-up |
| `resolve_link(target, source, name_index)` | `indexer.py` | relative, path, suffix, file name, longest shared folder prefix (R-VAULT-004.C7) |
| `RELATIONS`, `LEGACY_RELS`, `is_hub` | `semantics.py` | closed vocabulary with weight, inverse, group; hub rule (R-VAULT-008.C1) |
| `_Scope` | `query_search.py` | exclusions, daily logs, keyword scope, hubs skipped (reported in `hubs_skipped`); project scope: the named projects and, unless `projectStrict`, the ones they follow (R-VAULT-022.C9, #40) |
| `with_scope_notes` | `query_search.py` | R-VAULT-022.C9, R-VAULT-006.C10 (#40): adds the answer's `scope` block (`projects`, `projects_followed`, `strict`) to `search` and `context` answers, and to those and `neighborhood` and `route` the `warning` for a carried `--keyword` that is also a project id |
| `load_inventory`, `followed`, `scope_with_followed` | `projects.py` | the inventory table read by its header's column names, with the optional `predecessor` and `related` columns; one step of followed projects, resolved through aliases (R-VAULT-022.C9, #40) |
| `keyword_project_warning`, `unregistered_projects` | `projects.py` | R-VAULT-006.C10: a keyword carried in the projects table or named by the inventory; R-VAULT-022.C10: `doctor`'s `unregistered_projects` (id, note count, three sample paths), ids the inventory does not define as a project id (#40) |
| `recency_search`, `_mentions`, `mention_pattern` | `query_search.py`, `projects.py` | handoff answers; under `--project` the subject holds the named projects (not followed ones) and a daily log stays only when its text names one of them by id, name or alias, `-`, `_`, `.` and a space matching each other (R-VAULT-010.C8, #40) |
| `search` / `_search_pass` | `query_search.py` | bm25 AND then OR (or coverage), tag rows, exact file name, score factors (R-VAULT-007) |
| `_field_factor` | `query_search.py` | R-VAULT-007.C13 (#36): in the all-terms pass, the share of the title and headings holding the terms scales the bm25 score from `BODY_ONLY_FACTOR` (0.4) to 1.0, because FTS5's bm25 saturates the column-weighted frequency over the whole row and the C3 weights alone let a short body match win |
| `whole_token` / `_fts_query` | `query_search.py`, `pgstore.tsquery` | R-VAULT-007.C15 (#36): a capitalised term of five or fewer characters, or a term with a digit, is a quoted phrase without `*` (Postgres: `<->`, no `:*`); `_terms_per_path` counts it the same way |
| `_vector_list` | `query_search.py` | the vector candidates and the label `hybrid: full-text <ranking> + chunk vectors, …` that names the ranking; `HybridLabelTests` reads this module, and `query.py` holds no copy of the label |
| `_hybrid_seeds_one` | `query_context.py` | full-text list (50) + vector list (300 hits, floor) fused by RRF k = 60; `_fusion_guard`; weak match when the best similarity is below the weak level, an all-terms match included (R-VAULT-014.C4, #38); reranker |
| `_fusion_guard` | `query_context.py` | R-VAULT-014.C10–C11 (#35): beside an all-terms full-text match, drops vector-only candidates below the weak level; otherwise returns tiers that put candidates at or above it first (applied after the reranker too) |
| `hybrid_search` | `query_context.py` | `search --hybrid` (R-VAULT-007.C16, #39): `_hybrid_seeds` with `--limit` seeds (default 12) in the shape of a `search` answer, `terms_matched` counted for vector-only notes too; the best similarity alone sets `weak_match`; a handoff question goes to `recency_search`. The capture policy's check step runs it |
| `neighborhood` | `query_context.py` | best-first expansion, hop decay 0.6, `relates-to` cap 0.5, `--skip` (R-VAULT-009) |
| `context` | `query_context.py` | recency branch for handoff questions, else hybrid seeds; expansion depth 1, limit 10; `next` |
| `latest_question`, `latest_first`, `apply_latest` | `query_search.py` | R-VAULT-010.C7 (#37): a latest-result question (`latest`, `newest`, `most recent`, `current`) refills, within each run of scores within `NEAR_TIE` (10%) of the run's first, the places held by one note type newest `updated` first; `search` applies it to its results (unless `latestOrder: False`, as `_hybrid_seeds_one` asks), `_hybrid_seeds_one` to the fused order within each fusion tier before the seeds are cut (not after the reranker), `_hybrid_seeds` over fused phrasings; the answer carries `recency` |
| `route` | `query_graph.py` | Dijkstra on `−ln(weight × decay)`, `ROUTE_MIN_LINK` 0.6, `ROUTE_MIN_STRENGTH` 0.02 |
| `read_note` | `query_read.py` | `[VAULT-START …]` fencing, `--section`, `--raw` hash |
| `capture_note` | `capture.py` | routing, links check, near-copy check, write, backlinks, supersede, reindex, warnings |
| `check_link_targets`, `_check_relates_to` | `capture.py` | R-VAULT-017.C1–C2, before any write |
| `_refuse_project_keywords`, `_projects_for`, `_project_from_links` | `capture.py` | R-VAULT-016.C7–C8 (#41): a `--keywords` value that is an inventory id, and a capture left without keywords (after the `KEYWORDS.md` tag stand-ins), raise `CaptureError` (exit 2) before the existence check and any write; without `--project`, the project more than half of the resolved link targets carry (none on a tie), else the working directory's; `projectInferred` is `{project, source, hint}` |
| `note_projects`, `from_tags`, `inventory_ids` | `projects.py`, `indexer.py` | R-VAULT-022.C11 (#41): without `projects:`/`project:`, the tags that are inventory ids, then the folder's project; `index_vault` stores the inventory's ids in meta `projectsFromTagsIds` and runs a whole-vault index as a full pass when they changed (R-VAULT-005.C8) |
| `edit_note` | `edit.py` | hash check, link validation of added links only, near-copy check |
| `meta_note`, `_set_field` | `meta.py` | in-place rewrite of one front-matter field |
| `move_note`, `delete_note`, `merge_notes`, `retarget_text` | `organize.py` | dry run unless `apply`; `.trash/<stamp>/` |
| `mark_superseded`, `backfill` | `staleness.py` | `status:` line rewrite only |
| `chunk_note`, `embed_text`, `formula_dense` | `vectors.py` | R-VAULT-013.C12–C14 (#37): each chunk carries `text` and `embed`, the text the embedder gets (tokens without a letter, and numbers with a unit, left out); a section with more than `FORMULA_DENSE` (40%) formula tokens is embedded behind its heading and the note's summary; the hash is over `embed`, and `EMBED_RULE` (meta `embed_text_rule`) forces one whole-vault re-chunk when the rule changes |
| `Embedder` | `vectors.py` | one `vg-embed` process per invocation; JSON lines `texts` / `search` / `pairs` / `rerank` |
| `thresholds(db, cfg)` | `vectors.py` | model profile → index calibration → config → environment |
| `write_check` | `vectors.py` | refuse at `duplicate`, `nearCopy` and `similar` suggestions (R-VAULT-019) |
| `enrich.run`, `spawn_auto` | `enrich.py` | loopback check, lock, thread pool, append key file, reindex |
| `querylog.record`, `feedback`, `record_read` | `querylog.py` | `~/.specitout/vault-log.sqlite` (M-VAULT-5) |
| `publish_event` | `telemetry.py` | `O_APPEND` line + non-daemon thread POST, 250 ms |
| `curation_report` | `curation.py` | aggregates `viaPath` / `viaRel`, hubs, zero and any-term queries from the daily logs, and `absent_not_captured` |
| `absent_not_captured` | `querylog.py` | R-VAULT-025.C9 (#39): from the query-log database, opened read-only: queries whose latest report is `--absent` with no capture in the same session within `CAPTURE_WINDOW_MIN` (120) minutes, newest first, with the total count |
| `is_test_actor`, `is_compare_actor`, `project_scope` | `querylog.py` | actor exclusions (`test…`; `agent:compare…`, `bench…`) and the `--project` ids of a logged query |
| `replay_argv`, `returned_paths`, `replay_figures`, `replay_compare` | `runtime/eval/run_eval.py` | rebuild the CLI call from logged arguments; rank as the query log does (matches, then graph nodes) |

## Data flow

```mermaid
flowchart LR
  subgraph Session
    H[vault_hook.py session-start] -->|stats, vectors status| CLI
    A[agent] -->|context / capture / feedback| CLI[sio-vault cli.py]
  end
  CLI -->|reads| Q[query.py façade]
  CLI -->|writes| W[capture / edit / meta / organize]
  W -->|reindex paths| IX[indexer.py]
  IX --> DB[(index: SQLite or PostgreSQL)]
  IX --> V[vectors.py]
  V <-->|JSON lines| E[vg-embed process]
  Q --> DB
  Q --> V
  W --> V
  CLI -->|queryId, results| QL[(vault-log.sqlite)]
  CLI -->|query / note_created| EV[logs/vault-YYYY-MM-DD.jsonl]
  EV --> CU[curation.py]
  QL -->|absences, captures| CU
  CLI -.->|POST /events| APP[desktop app :4721]
  N[(vault Markdown notes)] --> IX
  W --> N
  EN[enrich.py] -->|loopback chat API| LM[local model]
  EN --> KF[(index-keys.jsonl)]
  KF --> IX
```

A `search --hybrid` call stops after the seeds. A `context` call: `cli.main` loads the configuration and store → `query.context` → `_hybrid_seeds_one`
(`search` for the full-text list, `_vector_list` through the embedder for the vector list, RRF, `_fusion_guard`, optional
`_rerank`) → `neighborhood` from the seeds → `emit_query` records the transaction, prints the answer (or its
brief form) and publishes the event. A `capture`: `capture_note` refuses a project id given as a keyword, validates links, infers the project (links,
then working directory), refuses a capture left without keywords, routes the
note, runs `write_check`, writes the file, adds backlinks, marks superseded notes, calls `index_vault` for the
touched paths, then the CLI records the capture and starts `enrich --auto` detached.

## Configuration

`~/.claude/specitout.json` (R-VAULT-029): `vault`, `db`, `port`, `store`, `readOnlyPrefixes`, `exclude`,
`ignoreDirs`, `memoryDir`, `dailyDir`, `inboxDir`, `projectsDir`, `maxFtsBytes`, `logs`, `monitor`, `logDb`,
`analysisDir`, `embedder` (`command`, `model`, `enabled`, `vectorFloor`, `weakAt`, `queryPrefix`),
`reranker`, `enrichment` (`file`, `url`, `models`, `workers`, `auto`, `allowRemote`), `chunking.prefix`,
`contextFormat`, `ranking`, `fusion`, `phraseFirst`, `entityLinking`. Environment switches are
listed in `sio-vault help` (`VG_*`); the experiments (`VG_FUSION`, `VG_PHRASE_FIRST`, `VG_RERANK`,
`VG_FTS_RANKING`, `VG_PG_*`) stay off by default until measured.

## Files written

| File | Writer |
|---|---|
| notes under the vault (never under `readOnlyPrefixes`) | write path |
| `<vault>/.trash/<YYYYMMDD-HHMMSS>/…` | `delete`, `merge --apply` |
| `~/.specitout/vault-graph.sqlite` (or the PostgreSQL database) | indexer, vectors |
| `<index>-keys.jsonl` | `enrich` |
| `~/.specitout/vault-log.sqlite` | query log |
| `~/.claude/specitout/logs/vault-YYYY-MM-DD.jsonl` | telemetry |
| `~/.specitout/analysis/proposals.jsonl` | proposals |
| `~/.specitout/eval/baseline-<date>.jsonl`, `replay-*.json` | `make_baseline.py`, `run_eval.py replay` (development only) |
| `~/.specitout/vectors-sync.lock`, `~/.specitout/enrich.lock` | session hook, `enrich` |
| `~/.claude/specitout.json` | `config --init` only |

## Error handling

Every failure in a command becomes `{"error": …}` with exit 2 (`emit_error`); `CaptureError` carries the
write path's refusals. Indexing catches per note (`WARN` on stderr). Telemetry, the query log, the near-copy
check and the enrichment spawn swallow their own failures so a command never fails because of them. An
unavailable embedder is a reason string, never an exception to the caller. The hooks catch everything and exit
0. The PostgreSQL store raises one `Vault store unavailable` message naming the fix.

## Tests

`runtime/tests/test_vault_*.py` and `runtime/tests/test_vectors.py`, on the fixture in
`runtime/tests/vaultfixture.py` (a synthetic vault, a throwaway index and `VG_LOG_DB`). The vector and
PostgreSQL cases skip when no embedder or store is installed. Each requirement's `TC-n` names its tests; the
hooks, the HTTP server's statuses and the watcher have none.

## Known debt

- `sio-vault serve` passes no configuration into the query options, so `/context` runs full-text only (no
  vector list, no project alias resolution or followed projects) and assigns no `queryId` (R-VAULT-028).
- `context --brief` prints neither the `scope` block nor the keyword-is-a-project `warning` (R-VAULT-010.C3 lists
  the brief fields).
- `sio-vault serve` and `sio-vault config` return the whole effective configuration, including the `tokens`
  object (forge API tokens) when one is set.
- The watcher runs a whole-vault pass only when a batch indexed and skipped nothing, so a deletion batched with
  an edit leaves the deleted note in the index until the next full pass (noted in
  `test_vault_indexer.py`).
- Hints and the `next` command still spell `vg`, the legacy alias.
- `sio-vault meta --remove-keywords` may still leave a note without keywords: it warns (`NO_KEYWORDS_WARNING`)
  where capture refuses (#41). Notes captured before #41 without keywords are `keywords backfill`'s (#42).
- `templates/vault-postgres/README.md` says `vector(384)`; the dimension follows the model (768 for
  arctic-embed-m).
- A baseline set's `absent` label is what the vault held when the query ran; captures that followed answer many
  of them, so a replay on a later index shows a low weak-flag recall. Compare replays of one set with each other.
- On `baseline-2026-12-21` the best chunk similarity does not separate absent from useful queries (medians 0.612
  and 0.553, absent higher): the calibrated level (0.365) flags 4% of the absent queries, and the default stays
  0.397 until the developer decides (#38).
- Code comments cite R-VAULT-0nn numbers of the earlier specification (SRC-17), which this specification
  renumbered; the prose of each requirement names the earlier number it carries.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
| 0.2.1 | 2026-12-14 | Evaluation scripts under `runtime/eval/` listed (audit #12) |
| 0.2.2 | 2026-12-14 | The hybrid label is built in `query_search.py`; its test reads that module, the façade's docstring no longer quotes it (#20) |
| 0.2.3 | 2026-12-15 | The evaluation scripts share `eval_common.py` (#22) |
| 0.2.4 | 2026-12-16 | `query.py` re-exports 45 names instead of 88; stale `query.py` comment in `capture.py` now names `query_graph.py` (#25) |
| 0.2.5 | 2026-12-21 | Compare actors left out of curation, project scope in feedback reports, baseline set and replay (#34) |
| 0.2.6 | 2026-12-21 | Hybrid fusion guard beside an all-terms match (#35) |
| 0.2.7 | 2026-12-21 | Title and heading matches first, whole-token short names and numbers in full-text search (#36) |
| 0.2.8 | 2026-12-21 | Latest-result tie-break; embedded text without figures and symbols, formula-dense chunks with heading and summary (#37) |
| 0.2.9 | 2026-12-21 | `weak_match` also beside an all-terms match, `VG_WEAK` and `weakMatch` removed; `calibrate_thresholds.py --baseline` calibrates the weak-match level on the baseline set (#38) |
| 0.2.10 | 2026-12-22 | Followed predecessor and related projects, `--project-strict`, `doctor` `unregistered_projects`, the keyword-is-a-project warning, project handoffs list only logs naming the project (#40) |
| 0.2.11 | 2026-12-22 | Captures without keywords or with a project id as keyword refused, project from link targets, tags that are inventory ids as projects (#41) |
| 0.2.12 | 2026-12-28 | `search --hybrid` for capture checks, `absent_not_captured` in curation (#39) |
