---
title: "Features: SIO-Vault knowledge vault"
def_version: 0.9.0
status: draft
updated: 2026-12-20
page_id: FEAT.VAULT
---

# Features: SIO-Vault knowledge vault

SIO-Vault keeps what agents work out — decisions, root causes, tool behaviour, derived facts — as plain
Markdown notes, and makes them the first place every session looks. A developer or an agent can:

- start every session with the vault's state and its two policies in context (F-VAULT-1);
- keep knowledge as typed, linked notes that a person can read and edit, indexed into a graph (F-VAULT-2);
- ask one scoped question and get the notes that answer it plus their linked context (F-VAULT-3), also by
  meaning when the optional embedder is installed (F-VAULT-4);
- record a finding mid-task with checks that keep the vault clean (F-VAULT-5), and repair or reorganise
  notes afterwards (F-VAULT-6);
- scope work by project (F-VAULT-7);
- measure retrieval from real use and feed it back into curation (F-VAULT-8);
- inspect the index and the graph's health (F-VAULT-9);
- keep the index in SQLite or PostgreSQL, serve it to the desktop app and keep it current (F-VAULT-10).

The client is `sio-vault` (alias `vg`); everything it prints is JSON. The book library client `sio-ref`
ships in the same plugin and is described under [Book references](references.md).

### F-VAULT-1 — Vault-first retrieval in every session

**Problem.** Earlier iterations had working query tools that agents did not use: the capability was never
the problem, putting the rule in front of every session was.

**Change.** A session-start hook prints the vault's live counts beside both policies, so the rule reads as a
fact about this session; a stop hook nudges for the daily log. The skills and agents only point at the
policies, so the rules live in one place.

Migrated from R-VAULT-001, R-VAULT-024, R-VAULT-025 and R-VAULT-030 of the earlier specification (SRC-17);
the earlier definition (SRC-18) had no feature for it.

### F-VAULT-2 — A knowledge graph of plain Markdown notes

**Problem.** A folder of notes is readable but not queryable; a database is queryable but not editable by a
person or an editor such as Obsidian.

**Change.** The notes stay the only source of truth. The index is a derived cache: nodes, typed weighted
edges, tags, keywords, projects, full text and chunk vectors, rebuilt from the files whenever needed. The
vocabulary is closed, so every edge has a meaning expansion can weigh.

Migrated in part from F-KNOW-4 of the earlier definition (SRC-18): knowledge in plain Markdown, the standard
library only. Its other clauses (a separate open-source project, a resolver extension point) are not built.

### F-VAULT-3 — Scoped, ranked retrieval with graph expansion

**Problem.** A full-text hit list alone misses the context around a note; a whole-graph dump costs too many
tokens; an unscoped query matches daily logs and topic maps that answer nothing.

**Change.** One `context` call seeds from the best matches and walks their typed links one hop, scoped
before ranking. Retrieval is iterative: when the first answer is not enough, the agent expands from the notes
it judged relevant with the command the answer prints.

Migrated from R-VAULT-006 to R-VAULT-014, R-VAULT-020, R-VAULT-029, R-VAULT-031 and R-VAULT-032 of the earlier
specification (SRC-17).

### F-VAULT-4 — Retrieval by meaning, kept optional

**Problem.** Full-text ranking finds notes that share the question's words; a question in other words finds
nothing, or only notes sharing one generic word.

**Change.** Vectors join full text as a second seed list, fused by rank, with model-specific thresholds
measured on the evaluation harness. Embedding runs in a separate process so the client itself stays on the
standard library (ADR-VAULT-2).

Migrated from F-KNOW-10 (hybrid seeds with rank fusion, a local reranker only if measured), F-KNOW-15 (questions
and aliases indexed per note) and F-KNOW-26 (calibrated weak-match thresholds) of the earlier definition
(SRC-18). As built, keys are written by a local model rather than by the capturing agent, and PageRank and
usefulness reranking are not built.

### F-VAULT-5 — Capture that checks before it writes

**Problem.** Capture used to write whatever it was given: a mistyped link target, an untyped strong link, a
silently ignored `--keyword` flag or a second note restating the first all made the vault worse.

**Change.** Every write passes the same checks before it touches a file, and indexes what it wrote before it
returns, so the next query already sees it.

Migrated from F-KNOW-11 of the earlier definition (SRC-18): the duplicate check at capture (as built, by
embedding similarity) and provenance through `--source` and `--confidence`. Its content-hash refusal of exact
duplicates and the `derived_from` field are not built.

### F-VAULT-6 — Repair and reorganise notes in place

**Problem.** A note captured without keywords is invisible to scoped queries, and a hand edit skips the
read-only guard, the vocabulary check and the reindex.

**Change.** Small, precise repair commands that change only what they name, and curation commands that show
their whole effect as a dry run first.

Migrated from R-VAULT-034, R-VAULT-038 and R-VAULT-039 of the earlier specification (SRC-17).

### F-VAULT-7 — Projects as note metadata

**Problem.** Projects used to be keywords, which mixed ownership with topic and let one project's notes
crowd every other query.

**Change.** Projects are their own field, index table and scope, defined once in an inventory note.

### F-VAULT-8 — Retrieval measured from real use

**Problem.** Without measurement, a retrieval tweak that helps one query silently hurts ten others.

**Change.** Query transactions and feedback live in their own database, apart from the derived index
(ADR-VAULT-4); daily event logs feed the curator; the harness measures each change.

Migrated from F-KNOW-13 (a retrieval evaluation harness, no LLM judge) of the earlier definition (SRC-18) and
from R-VAULT-021, R-VAULT-022, R-VAULT-028, R-VAULT-037, R-VAULT-040 and R-VAULT-041 of the earlier
specification (SRC-17). The harness's frozen 150–250 query set and its regression-gate use are not built as
stated; its data set is generated by a local model.

### F-VAULT-9 — Graph health and inspection

**Change.** Read-only health and inspection commands, all JSON, so a skill or the app can act on them.

Migrated from R-VAULT-035 and R-VAULT-036 of the earlier specification (SRC-17).

### F-VAULT-10 — A choice of index store, a local API and a watcher

**Change.** One `Db` interface over two stores; a standard-library PostgreSQL client keeps the dependency rule.

Migrated from ADR-1 and R-VAULT-033 of the earlier specification (SRC-17).

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.9.0 | 2026-12-20 | #34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42) |
| 0.2.0 | 2026-11-29 | Page created |
| 0.2.0 | 2026-11-29 | Page created |
