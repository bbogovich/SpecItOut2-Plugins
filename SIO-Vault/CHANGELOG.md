# Changelog

## 0.13.18 — 2026-12-28
- **Correction** (issue #39). The feature ids in the 0.13.17 entry; nothing else changed.

## 0.13.17 — 2026-12-28
- **Feature** (issue #39, F-VAULT-1, F-VAULT-3, F-VAULT-8; R-VAULT-007.C16, R-VAULT-025.C9, R-VAULT-002.C14). The bundled vault runtime: `search --hybrid` ranks by full text and chunk vectors together, with the seeds of a hybrid `context` and the answer shape of `search` (`retrieval.mode` `hybrid`, each note's `similarity`); without vectors it runs full text and says so in `retrieval.note`. Plain `search` is unchanged. The capture policy's check step runs `search "<key phrase>" --hybrid`. `curation` adds `absent_not_captured`: the queries reported `--absent` that no capture in the same session followed within 120 minutes, each with its query id, text and session, and their number in `absent_not_captured_queries`. The 170 `search` queries of the 2026-12-21 baseline set, replayed without and with `--hybrid`: top-1 useful 0.463 in both (19 of 41), recall@3 0.663 → 0.768; the whole set replayed with this release and the one before gives the same answers.
- Tests: `runtime/tests/test_vault_capture_checks.py` (sixteen tests).

## 0.13.16 — 2026-12-22
- **Feature** (issue #41, F-VAULT-5, F-VAULT-7; R-VAULT-016.C7, C8, R-VAULT-022.C11, R-VAULT-005.C8). The bundled vault runtime: `capture`, `memory` and `trouble` refuse (exit 2, nothing written) a note that would be left without keywords once the `KEYWORDS.md` tags have stood in, where they used to warn, and refuse a `--keywords` value that is a project id of the inventory, naming `--project <id>`. Without `--project`, a capture takes the project that more than half of its `--link` targets carry (none on a tie) before the working directory's, and `projectInferred` is now `{project, source, hint}` with `source` `links` or `cwd`. The indexer takes the tags of a note that are inventory ids as its projects when it has no `projects:` or `project:`, followed by its folder's project; a change to the inventory's ids makes the next whole-vault index a full pass, so the first index after this release is a full pass. On the developer's vault 261 notes gain projects from their tags and 36 notes filed under a project folder gain a second one. The capture policy names `--keywords` in every capture command and the project inference from links.
- Tests: `runtime/tests/test_vault_capture_metadata.py` (eight tests); capture tests that wrote notes without keywords now pass them, and the warnings they checked are refusals.

## 0.13.15 — 2026-12-22
- **Feature** (issue #40, F-VAULT-7; R-VAULT-006.C10, R-VAULT-022.C9, C10, R-VAULT-010.C3, C8). The bundled vault runtime: the project inventory may name `predecessor` and `related` projects (two optional columns of the `Projects/projects.md` table, read by the header's names); `--project <id>` then also keeps seeds from those projects (one step) and lists them in the answer's `scope.projects_followed`, and `--project-strict` scopes to the named projects alone; `vg projects` shows both columns. `doctor` reports `unregistered_projects`: each id notes carry that the inventory does not define, with its note count and up to three sample paths. A `--keyword` that notes carry and that is also a project id runs as given, with a `warning` naming `--project <id>` (in `search`, `context`, `neighborhood` and `route`). A handoff answer under `--project` lists only the daily logs that name the project by id, name or alias. `context --brief` keeps the answer's `scope` and `warning`. The retrieval policy names followed projects, `--project-strict` and the warning.
- Tests: `runtime/tests/test_vault_project_scope.py` (nine tests).

## 0.13.14 — 2026-12-21
- **Feature** (issue #38, F-VAULT-4; R-VAULT-014.C4, C12, R-VAULT-002.C13). The bundled vault runtime: hybrid `retrieval.weak_match` is set whenever the best chunk similarity is below the model's weak-match level, also beside a full-text match covering every term, which was never weak before ("nextstep pack" in mockitdown now replays weak at 0.36); the `VG_WEAK` / `weakMatch` switch that kept the old rule is gone. `runtime/eval/calibrate_thresholds.py --baseline <set> [--write]` picks the weak-match level with the highest Youden's J on a baseline set (absent = positive): 0.365 on the 2026-12-21 set, precision 1.000 and recall 0.043, because best similarity does not separate absent from useful queries there (medians 0.612 and 0.553). The default stays 0.397 until the developer decides (#38). The vault policies no longer state a level and name `sio-vault vectors status`. Replay of the 2026-12-21 baseline set: top-1 useful 0.407 → 0.407 (24 of 59), recall@3 0.630 → 0.630, weak-flag precision 0.714, recall 0.036 (unchanged).
- Tests: `runtime/tests/test_vault_weak_match.py` (five tests).

## 0.13.13 — 2026-12-21
- **Feature** (issue #37, F-VAULT-3, F-VAULT-4; R-VAULT-010.C7, R-VAULT-013.C12–C14). The bundled vault runtime: a question asking for the latest result (`latest`, `newest`, `most recent`, `current`) breaks near-ties (scores within 10%) between notes of the same type by their `updated` date, newest first, in `search` and hybrid `context`, and says so in `recency`; before a chunk is embedded, tokens without a letter (`0.397`, `±15`, `→`) and numbers with a unit (`15ms`, `40%`) are left out of the embedded text, and a chunk whose section is more than 40% formula or symbol tokens is embedded behind its heading and the note's summary. The chunk hash is taken over the embedded text, and a new embedded-text rule (meta `embed_text_rule`) re-chunks the vault once, re-embedding only the chunks whose embedded text changed. Notes and full-text rows are unchanged. Replay of the 2026-12-21 baseline set: top-1 useful 0.373 → 0.407 (22 → 24 of 59), recall@3 0.613 → 0.630.
- Tests: `runtime/tests/test_vault_latest_and_embedded_text.py` (six tests).

## 0.13.12 — 2026-12-21
- **Feature** (issue #36, F-VAULT-3; R-VAULT-007.C13–C15). The bundled vault runtime: in `search`'s all-terms pass a note keeps its full bm25 score when its title or headings hold every query term and 0.4 of it when they hold none (in proportion between), because FTS5's bm25 folds the column weights into one saturated frequency over the whole note and let a short body match outrank notes titled with the query; a query term of five or fewer characters written with a capital, and a term with a digit, is matched as whole tokens rather than as a prefix, so "GUI" no longer matches "guide", "Psion" no longer matches "psionic" and "4.2" matches only "4.2" (the Postgres store builds the same query). Body length normalisation (C14) is bm25's own and unchanged. `search "GUI history research"` now ranks a `gui-history-research-*` note first. Replay of the 2026-12-21 baseline set: top-1 useful 0.339 → 0.373 (20 → 22 of 59), recall@3 0.621 → 0.613.
- Tests: `runtime/tests/test_vault_fulltext_ranking.py` (six tests).

## 0.13.11 — 2026-12-21
- **Feature** (issue #35, F-VAULT-4; R-VAULT-014.C10–C11). The bundled vault runtime: hybrid `context` seeds no longer take a vector-only note (no full-text match, not named by the query) below the weak-match level when full text found a note covering every term, so a decisive match is no longer followed by unrelated neighbours at 0.29–0.35 ("Psion Series 3a", "QNX Photon", "OS/2 Warp 4 Workplace Shell"); when no full-text match covers every term, candidates at or above the weak-match level rank ahead of the rest, so a strong match by meaning is not buried under one-word full-text hits. `--retrieval vector` is unchanged. Replay of the 2026-12-21 baseline set: top-1 useful 0.339 → 0.339 (20 of 59), recall@3 0.605 → 0.621.
- Tests: `runtime/tests/test_vault_hybrid_fusion.py` (four tests).

## 0.13.10 — 2026-12-21
- **Feature** (issue #34, F-VAULT-8; R-VAULT-023.C9, R-VAULT-025.C8, R-VAULT-030.C7–C8). The bundled vault runtime: `sio-vault curation` leaves out the events of actors whose name starts with `agent:compare` or `bench` (backend comparisons, benchmarks and replays) unless `--include-compare`, and reports them as `compare_excluded`; `feedback recent` shows each query's `project` scope (the ids given to `--project`, `[]` when unscoped) and `feedback stats --by project` groups by it, unscoped queries under `""`. Development only, not shipped: `runtime/eval/make_baseline.py` freezes a labelled baseline set (`useful` and `absent` queries, test and compare actors left out) from the query log into `~/.specitout/eval/baseline-<date>.jsonl` and never overwrites one; `run_eval.py replay <set> [--compare EARLIER]` re-runs it as `agent:compare` with logging off and reports top-1 useful, recall@3 and the weak flag's precision and recall.
- Tests: `runtime/tests/test_vault_baseline.py` (four tests).

## 0.13.9 — 2026-12-16
- **Refactor** (issue #25, A-ISSUE-2, A-VAULT-3, A-LIFE-1; no behaviour change). The two facades stop re-exporting names nobody reaches through them: `issues/api.py` drops 24 private names (`_Unset`, `_commit_msg`, `_queue_guard`, `_push_issue`, `_settle`, `SETTLE_ACTOR` and the like) and `vault/query.py` drops 43 (private helpers, constants and shared names such as `_Scope`, `_rerank`, `HOP_DECAY`, `TYPE_BOOST`); every public function stays, and so do the private names a test or an eval script uses (`api._mutate_local`, `query._entity_list`, `query._passage`, `query._hybrid_seeds`). `lifecycle.py` and `sio_docs.py` no longer import each sibling twice (star and explicit list); the stale `query.py` reference in a `capture.py` comment now names `query_graph.py`; unused imports are gone from `vectors.py` (`struct`), `policy.py` (`subprocess`) and `capture_eval.py`.
- Tests: unchanged.

## 0.13.8 — 2026-12-14
- **Refactor** (issue #20, A-VAULT-3; no behaviour change). The docstring of the bundled runtime's `specitout/vault/query.py` no longer quotes the hybrid label's source text; the label is built in `query_search.py`, and its test now reads that module.
- Tests: one test changed on purpose (`HybridLabelTests` asserted where the code sits in the source, not what it does); the rest unchanged.

## 0.13.7 — 2026-12-14
- **Refactor** (issue #17, A-VAULT-3; no behaviour or output change). The bundled runtime's `specitout/vault/query.py` (1805 lines) is split: `query_util.py` (leaf: `with_db`, option and JSON helpers, keyword lists), `query_search.py` (scope, full-text passes, recency and coverage, the vector candidate list), `query_read.py` (inventories, note reads, stats, doctor, path resolution), `query_context.py` (neighborhood, hybrid seeds, rerank, `context`) and `query_graph.py` (path, route); `query.py` (115 lines) re-exports every name its importers use. Imports run one way (util, then search and read, then context and graph).
- Tests: unchanged; retrieval output verified byte-identical against the previous SIO-Vault build on a copy of the real index (context, search, neighborhood, node, read, path, route, recent, keywords, tags, area, projects, stats, with and without `--brief`, `--keyword`, `--project`).

## 0.13.6 — 2026-12-14
- The bundled runtime carries the split of the issue client's `api.py` into `_ctx`, `issue_write`, `queue_api` and `notes` (issue #16, A-ISSUE-2, A-ISSUE-7; no behaviour change).

## 0.13.5 — 2026-12-14
- **SIO-Vault stands alone** (issue #10, R-VAULT-002 C12). `vault-capture` no longer mentions `sio-delegate`, `vault-maintain` no longer asks for a session-start model override, the librarian and curator no longer cite `agent-contract`, and the build stamps each agent's `plugin_version` with the plugin's version and fails on `sio-policy`, `sio-delegate`, `vio-delegate` or `agent-contract` in a skill, agent or policy.

## 0.13.4 — 2026-12-14
- The bundled runtime carries the issue client's starting-label change (every issue opens at `triage`; `issues create --milestone`), issue #9, R-ISSUE-008 C3 C12.

## 0.13.3 — 2026-12-14
- `vault-maintain` no longer asks for a `sio-delegate model` lookup before starting `vault-curator`: it passes the `model` the session start lists as that agent's override, else none (issue #8, R-LIFE-024 C2).

## 0.13.2 — 2026-12-14
- First build of that change (superseded by 0.13.3).

## 0.13.1 — 2026-12-14
- **Agent effort.** `vault-curator` runs at effort `medium`, `vault-librarian` and `vault-scribe` at `low` (models unchanged: `sonnet`, `haiku`, `haiku`).

## 0.13.0 — 2026-11-29
From the 2026-11-28 efficacy analysis: every client version re-measured on one frozen index and 233 real
logged queries plus 120 project-work queries (runtime/eval/project_eval.py). Adopted: x2 (answer in the top 3
on real queries 72.5 → 77.7, nDCG@5 0.603 → 0.645, precision@3 60.1 → 64.6, all significant; tokens unchanged).
- **Embedding model: snowflake-arctic-embed-m-v1.5** (Apache-2.0, 768 dimensions) replaces bge-small-en-v1.5.
  `scripts/setup_embedder.sh` fetches it (pinned revision, SHA-256 checked; `--model bge-small` for the old one).
  The client uses it once installed and keeps bge-small until then (`vectors status` says `upgrade`). The model
  change re-embeds every chunk on the next index (`sio-vault vectors build`, ~11 min for 2,600 notes on an M1
  Max). Queries carry arctic's instruction prefix. Postgres stores retype their vector columns.
- **Per-model levels.** The retrieval floor and weak-match level, the capture near-copy levels and the
  curator's similar-pairs band are per model (`MODELS` in vectors.py): arctic 0.256 / 0.397 with key chunks
  (0.245 / 0.367 without), calibrated by percentile match against bge-small; the index's own calibration and
  the configuration still override them.
- **Enrichment keys (doc2query).** `sio-vault enrich` has a local model write a summary, 3–5 questions, 3
  queries and up to 8 aliases per note into `<index>-keys.jsonl` (resumable by content hash; read-only areas,
  daily logs and hubs are never sent; loopback servers only unless `enrichment.allowRemote`). The indexer adds
  them as extra chunks and full-text terms; key chunks are left out of note vectors, so near-copy checks
  compare like for like. A capture starts a detached `enrich --auto` for the new note and session start runs
  one after the vector catch-up; `--auto` only uses a model the server has already loaded. Turning keys on
  re-chunks every note once. `enrich status` and the session-start line report notes without current keys.
- **sio-ref**, the book reference client, ships with SIO-Vault: one FTS5 row per table-of-contents section of
  every EPUB (NCX or nav) and PDF (outline via the PDFKit helper `scripts/setup_ref.sh`; 8-page windows
  without one). `search`, `toc`, `read` (paged, wrapped in REF-START/REF-END), `catalog`, `build`
  (incremental). Library folder from `ref.root` in the configuration. A search with no section matching every
  term returns nothing and a hint (`--loose` for the old any-term list: 0 of 70 such fallbacks answered).
  Measured: vault + books answer 25% of reference-type questions against 12% for either alone.
- Policy: a **Book references** passage sends general technique, pattern and algorithm questions to `sio-ref`
  by question kind (weak_match does not predict when the books help).
- Experiments kept behind switches (measured, not adopted): `context --also` rephrasings (lower top-match
  quality), chunk prefixes `lead` / `summary` (no gain), sio-ref `SIO_REF_RANK=v2` (no gain).

## 0.12.0 — 2026-11-25
From the accepted proposals of the 2026-11-16 and 2026-11-25 analyses (ledger VP-7 … VP-25).
- **Correct absences (VP-20).** `feedback <id> --absent` reports a lookup that found nothing because the vault
  did not hold it yet. Captures are recorded in the query log (`captures`); a none-useful query followed in the
  same session (within 120 min) by a capture whose file name shares a distinctive word with the query also
  counts as a correct absence. `feedback stats` reports `correct_absence` and `misses`; `answered` and
  `top1_useful_rate` now exclude correct absences (`answered_raw` keeps the old figure). `feedback
  backfill-captures` records earlier captures from the telemetry logs. On the 10-day log: search answered
  0.31 → 0.52, hybrid context 0.63 → 0.74.
- **Feedback questions (VP-16).** A `--question` that asks whether the results helped ("Did the vault help …?")
  or only restates the query is refused, with an example of a need-shaped question.
- **Stats labels (VP-25).** `--by retrieval` groups by mode and command: `hybrid (context)`, `text (search)`.
- **search says when it is weak (VP-21).** On an any-term fallback, the best chunk similarity decides (as in
  hybrid): below 0.70 the answer is flagged `weak_match`. Every search carries a `retrieval` block, so the query
  log records best_similarity and weak_match for searches too.
- **Handoff questions (VP-22).** A query naming handoff / re-entry / left off / last session is answered from the
  notes and daily logs about its subject (the rest of the query plus --project), newest first.
- **Project scopes (VP-13).** `--project` accepts any inventory id, name or alias; one with no notes yet returns
  an empty answer and a hint instead of "unknown project".
- **Keywords (VP-14).** Tags that are vocabulary keywords (KEYWORDS.md) are indexed as keywords too, so
  `--keyword swiftui` reaches a note only tagged #swiftui (live vault: notes without keywords 235 → 127). Capture
  writes them as keywords when no `--keywords` are given. `doctor` lists `without_keywords`. The first index after
  upgrading runs a full pass once.
- **Origin of captures outside projects (VP-17).** A capture outside every registered project (and not
  `--project none`) is tagged with the working folder's slug and records `origin:`.
- **Curation (VP-18, VP-19, VP-24).** `similar_unlinked` leaves daily logs out (live: 696 → 471 pairs, real
  near-duplicates first); `same_name_notes` lists notes sharing a file name across folders; `source` states
  which log the report reads and how its count differs from `feedback stats`.
- Policies: keep the question's proper noun in the query terms (VP-23); report empty capture checks with
  `--absent`; daily-log entries carry the project tag and the session's last entry says what is next (the
  re-entry note, VP-22).

## 0.11.0 — 2026-11-18
- `relink [--apply]`: repairs dangling links that spell a path that no longer exists (a folder renamed
  or a note moved outside `move`, e.g. in Obsidian). Each is rewritten to the path of the one note that
  now has that file name; ambiguous or unknown names and name-only dangling links are listed, not
  changed; read-only notes are reported, never written. Rewritten notes are reindexed.

## 0.10.0 — 2026-11-18
- **Renamed VaultItOut → SIO-Vault** (plugin id `sio-vault`, directory `SIO-Vault/`). Supporting components
  of the SpecItOut system are named for what they are; the *ItOut* suffix is kept for applications the user
  works in. The CLI was already `sio-vault`; agents and skills are now `sio-vault:vault-curator`,
  `sio-vault:vault-query` …; the OpenCode installer is `sio-vault-opencode`; `VAULTITOUT_ROOT` is
  `SIO_VAULT_ROOT`. Install: `claude plugin install sio-vault@specitout-plugins --scope user`, then
  uninstall `vaultitout@specitout-plugins`.

## 0.9.0 — 2026-11-18
Curation writes that keep notes and the index consistent (for the Vault Analysis Curation screen).
Every one is a dry run unless `--apply`; read-only areas are never written.
- `move <note> <folder> [--name N]`: references that spell the note's path (or its old name, on a
  rename) are rewritten; the note's chunk vectors move with it; referencing notes are reindexed.
- `delete <note> [--keep-links]`: the file goes to `<vault>/.trash/<stamp>/`; links to it are removed
  and body wikilinks to it become plain text.
- `merge <keep> <absorb>`: the dry run returns both texts and a mechanical draft; `--apply --file`
  writes the merged text to `<keep>` (guarded by `--expect-keep/--expect-absorb` hashes), points every
  reference to `<absorb>` at `<keep>`, and trashes `<absorb>`.
- `supersessions`: every newer/older pair from `supersedes` / `superseded-by` links and the
  `supersedes:` field. `inbox [note]`: inbox notes with folder suggestions (links, capture routing,
  nearest notes by meaning). `terms keyword|tag [rename|drop|declare|undeclare]`: the inventory joined
  with KEYWORDS.md / tags.md, and changes across every writable note.
- vault-curator: a scoped pass over named notes; merge candidates are reported, not merged.

## 0.8.1 — 2026-11-18
- `context --entity-links`: the opt-in entity-link seeds as a flag (beside `VG_ENTITY`), so a shown
  command line reproduces the query (the Vault Analysis workbench uses it).
- `--brief` and `--entity-links` never take a value, so they work before the query terms too.

## 0.8.0 — 2026-11-18
From the 2026-11-18 assessment of the vault client. Measured on the 131-question set (copy of the live
index): ranking unchanged (hit@1 47, hit@5 69, MRR@10 0.433, target in answer 66); `--brief` answers
median 2,096 → 966 tokens with the same 66 targets in the answer.
- **Superseded notes stop ranking as current.** `capture|memory|trouble --supersedes <old>` sets the old
  note's `status: superseded` (only that line and `updated`) and leaves it out of the near-copy refusal.
  `sio-vault superseded [--apply] [--types …|all]` backfills earlier ones: finding types (memory, decision,
  troubleshooting) by default, because a `supersedes` link between reference notes often records technology
  succession; read-only areas are never written. Live vault: 44 notes marked, 35 left for the curator.
- **Implicit feedback.** `read` of a returned note is logged in a new `reads` table, tied to the same session's
  latest query that returned it (or `--query-id`); `feedback stats` reports it as `implicit` (read-through,
  top-1 read). The session id now comes from `CLAUDE_CODE_SESSION_ID` — before, every logged query had an
  empty session because only `CLAUDE_SESSION_ID` was read, which Claude Code does not set.
- **`context --brief`** (or `VG_BRIEF=1`, config `contextFormat: "brief"`): matches with section and summary,
  linked notes with how they were reached, no edge list; the query log keeps the full result. The retrieval
  policy now queries with `--brief`.
- **Entity-link seeds** (opt-in, `VG_ENTITY=1` / `entityLinking`): notes whose short title (2–4 content words)
  the query names join the fusion as a third list. No change on the evaluation set (it avoids note wording);
  fires on 3 of 72 real logged queries. Kept off until real feedback shows a gain.
- **Fix:** the embedder opened the index read-only, which fails on a WAL database no other process holds open,
  so the near-copy check on capture was silently skipped ("unchecked: … unable to open database file"). The
  client now holds a connection open while the embedder reads.
- **Fix:** the hybrid method label said "full-text coverage" while the default ranking is bm25.

## 0.3.0 — 2026-11-15
- **Vector retrieval** (R-VAULT-043 – 047): `vg index` splits notes into heading chunks (title and keywords
  prefixed), stores one bge-small-en-v1.5 vector per chunk in the index database, and re-embeds only changed
  chunks; `vg context` seeds from reciprocal rank fusion of full-text and vector rankings and names each match's
  best section; capture, memory, trouble and edit refuse a near-copy (cosine ≥ 0.95, `--allow-similar`) and return
  close notes as link candidates; `vg curation` lists similar unlinked pairs (0.90–0.95).
- **Full-text ranking by query coverage** (R-VAULT-007, -008): one any-term pass, window ≥ 200, coverage score,
  bm25 (weights for every column) as the tie-break.
- `sio-vault vectors status|build|sync`: initial load and catch-up for notes changed outside the client; the
  session-start hook runs `vectors sync` in the background (at most every 10 minutes) and reports coverage.
- Embedders, called as a process (R-VAULT-027): `native/vg-embed` (Swift + Accelerate, macOS) and
  `native/vg-embed-py` (onnxruntime + numpy in their own venv, Linux); both match the reference model
  (cosine ≥ 0.9999999, identical tokens). `scripts/setup_embedder.sh` builds/installs one and fetches the pinned
  model with SHA-256 checks. Without an embedder everything works full-text only and says so.

## 0.2.0 — 2026-11-15
- Sole owner of the vault skills, agents, policies, hooks and commands; only the vault client package is copied, from `../runtime`.

## 0.1.1 — 2026-11-15
- Moved into SpecItOut-Plugins; `build_vaultitout.py` copies from `../SpecItOut` by default; marketplace `specitout-plugins`.

## 0.1.0 — 2026-11-15
- First build: the vault split out of SpecItOut so it can be enabled globally while SpecItOut and VibeItOut
  are enabled per project (audit D55).
- Copied from SpecItOut-Plugin 2.0.0-proposal.13 (`shared.json`): `sio-vault`, the vault runtime, the
  `vault-retrieval` and `vault-capture` policies, skills `vault-query`, `vault-capture`, `vault-maintain`,
  agents `vault-librarian`, `vault-scribe`, `vault-curator` (`sio-policy` references adapted to `vault-policy`).
- Own: `bin/vg` (alias), `bin/vault-policy`, `scripts/vault_hook.py` (SessionStart, Stop),
  `scripts/build_vaultitout.py`.
