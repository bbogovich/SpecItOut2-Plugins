---
title: "SIO-Vault knowledge vault"
spec_version: 0.11.2
status: draft
updated: 2026-12-28
page_id: VAULT.1
---

# SIO-Vault knowledge vault

What `sio-vault` and the SIO-Vault plugin do, clause by clause. The requirements fall into six groups:

| Group | Requirements |
|---|---|
| Sessions and the CLI contract | R-VAULT-001 (hooks), R-VAULT-002 (policies, skills, agents), R-VAULT-003 (JSON output, flags, launchers), R-VAULT-029 (configuration) |
| The graph and its index | R-VAULT-004 (note format, vocabulary), R-VAULT-005 (indexing), R-VAULT-027 (store), R-VAULT-028 (HTTP API, watcher) |
| Retrieval | R-VAULT-006 (scopes), R-VAULT-007 (full-text ranking), R-VAULT-008 (what is left out), R-VAULT-009 (expansion, context), R-VAULT-010 (handoff, brief, phrasings), R-VAULT-011 (path, route), R-VAULT-012 (reading) |
| Retrieval by meaning | R-VAULT-013 (chunk vectors, embedder), R-VAULT-014 (hybrid seeds, weak match), R-VAULT-015 (enrichment keys) |
| Writing | R-VAULT-016 (capture, daily log), R-VAULT-017 (links), R-VAULT-018 (read-only areas), R-VAULT-019 (near-copies, superseding), R-VAULT-020 (edit, meta), R-VAULT-021 (reorganising), R-VAULT-022 (projects) |
| Measurement and health | R-VAULT-023 (query ids, feedback), R-VAULT-024 (event log), R-VAULT-025 (curation), R-VAULT-026 (health, inspection), R-VAULT-030 (proposals, evaluation harness) |

Every requirement here was written after the code it describes (`reverse_engineered: true`), and the
earlier specification's R-VAULT items it carries forward are named in each requirement's prose. Command names
use `sio-vault`; the `next` command and the hints the client prints still spell the alias `vg`, which runs the
same client. The components named as subjects are the elements of the
[architecture](architecture/vault.md).

### R-VAULT-001 — Session-start context and the end-of-turn nudge

A hook fires deterministically, and a rule stated beside live counts reads as a fact about this session.
Saying "unavailable" out loud keeps an agent from silently skipping the rule. The background catch-up keeps
vectors and enrichment keys current for notes edited outside the client (in Obsidian, or synced from another
machine) without delaying the session.

Migrated from R-VAULT-001 (the injected rule and counts) and R-VAULT-024 (hooks never fail a session) of the
earlier specification (SRC-17). As built, the hook injects both policies whole, including the feedback
passage the earlier text kept out of it, and there is no session-end hook.

---

### R-VAULT-002 — Policies, skills and agents

The policies are the vault's contract with agents; the skills, agents and hook only deliver them. Keeping the
feedback request and the book-reference rule in their own passages lets either be withdrawn without
rewording the retrieval rule.

Migrated from R-VAULT-001 (C3–C6: the feedback passage), R-VAULT-023 (the bounded curator), R-VAULT-025 (the
agents' tools) and R-VAULT-030 (the iterative procedure) of the earlier specification (SRC-17). As built, the
procedure lives in the policy, and the `vault-query` skill points to it. R-NOTE-001's rule (every vault access
goes through the client) reaches agents through C7; its app-side clauses are not this plugin's.

---

### R-VAULT-003 — Every command prints one JSON object

Skills and agents branch on the payload, so stdout must parse as JSON every time, errors included. A write
command that silently ignored a mistyped flag (`--keyword` for `--keywords`) once wrote notes no scoped query
could find; every write command now refuses an undefined flag before it writes.

Migrated from R-VAULT-002 and, in part, R-VAULT-026 of the earlier specification (SRC-17). As built, the
launchers run the plugin's bundled package, not a `dist/current` build, and find `python3` on the `PATH`.

---

### R-VAULT-004 — Note format and the closed relation vocabulary

The vocabulary is closed so that every edge has a meaning expansion can weigh: an unknown relation degrades
to `relates-to` rather than creating an edge class nothing traverses, and `sio-vault doctor` reports it.

Migrated from R-VAULT-003 (the closed vocabulary) and R-VAULT-004 (link weight resolution) of the earlier
specification (SRC-17), with the note and link fields of M-VAULT-1 and M-VAULT-2.

---

### R-VAULT-005 — The index is derived, and incremental

**Requires:** R-VAULT-004

The index is a cache with a schema: deleting it loses nothing. Incremental runs compare the file's
modification time first and its content hash second, so a touched but unchanged file costs one hash.

Migrated from R-VAULT-005 of the earlier specification (SRC-17), with the WAL and rebuild constraints of the
earlier A-VAULT-2.

Agents asked the vault what had been proposed or measured and found nothing, because the ledger and the assessments lived outside it (VP-30).

---

### R-VAULT-006 — Keyword and project scopes narrow; they never boost

Keywords are a narrower vocabulary than tags, chosen to scope a query, so they filter before ranking rather
than boost. A scoped miss is as likely a wrong scope as a vault gap, so an unknown scope is an error that
names the nearest ones, and it is still logged for curation.

Migrated from R-VAULT-006 of the earlier specification (SRC-17); the project scope is new.

A project id used as a keyword silently narrowed a query to the few notes that carry it as a keyword (VP-26).

---

### R-VAULT-007 — Full-text ranking

The bm25 all-terms-then-any-term order was measured better than query-coverage ranking on an independent set
of 131 questions, and four to seven times faster (ADR-VAULT-3); coverage stays available for measurement.

Migrated from R-VAULT-007, R-VAULT-008 and R-VAULT-014 of the earlier specification (SRC-17). As built, the
earlier coverage score is no longer the default (C1, C10) and the bm25 window is `max(4 × limit, 40)`.

Field weights alone did not keep a short note that mentions a phrase from outranking the notes titled with it (VP-45: "GUI history research", re-run ten times), and long multi-topic notes won all-terms matches (VP-15). Prefix expansion turned short proper nouns and numbers into matches on unrelated words (VP-38: "OPENSTEP 4.2" matched "rev 4"). Capture checks run `search --hybrid`, so a paraphrased existing note is found before a duplicate is written (VP-43).

As built (#36). FTS5's bm25 adds the column-weighted frequencies of a term into one frequency, saturates it, and
normalises it by the length of the whole row; the column weights of C3 therefore bought a long note titled with
every term little against a short note repeating the terms in its body, and the confidence and type factors of C4
then decided the order. Prefix expansion made it worse: `"GUI"*` also matched "guide". The all-terms pass now
keeps a match's full score when the title or the headings hold every term, and 0.4 of it when they hold none,
in proportion between (C13). On the labelled baseline 0.4 and 0.6 gave the same top-1 figure; only at 0.4 does a
`verified` note holding one of the terms in its title stop outranking the `observed` notes titled with all three
(VP-45). The
length normalisation of C14 is bm25's own (b 0.75 over the row length) and needed no change. A whole-token term
of C15 is a quoted FTS5 phrase without `*`, so `4.2` is the tokens `4` `2` in order and nothing else; the
Postgres store builds the same query (`4 <-> 2`, no `:*`).

As built (#39). `search --hybrid` is the seed step of `context` without the expansion: the same fusion, guard and
weak-match rule, up to `--limit` notes (default 12), each with its `similarity` when the vector list holds it. The
best similarity alone decides `weak_match`, so a near note clears the flag the any-term pass would have set. On the
170 `search` queries of the 2026-12-21 baseline set, `--hybrid` left top-1 useful at 0.463 (19 of 41) and raised
recall@3 from 0.663 to 0.768. A scope still decides first: a note without a project stays out of a `--project`
check, hybrid or not.

---

### R-VAULT-008 — Hubs, exclusions, daily logs and stale notes are left out

Hubs link to everything under a topic: as a seed they match any query and as a step they pull in a whole
sibling set (measured: most notes reached through `part-of` from a hub were unrelated). Daily logs mention
everything worked on that day. Both stay reachable by asking for them.

Migrated from R-VAULT-009, R-VAULT-010 and R-VAULT-011 of the earlier specification (SRC-17); the stale-note
rule (C5) is new.

---

### R-VAULT-009 — Graph expansion and the context answer

**Requires:** R-VAULT-007, R-VAULT-008

Structural links weigh about 1.0, so without a per-hop decay a note two hops away ties with a direct
neighbour. Depth 1 and ten nodes were measured at 42 % precision for about 1.7k tokens, against 29 % at
about 3.4k for depth 2 and 25 nodes; deeper context comes from a second round instead.

Migrated from R-VAULT-012, R-VAULT-013, R-VAULT-029 and R-VAULT-031 of the earlier specification (SRC-17).

---

### R-VAULT-010 — Handoff questions, brief answers and alternative phrasings

**Requires:** R-VAULT-009

A handoff question is answered by the newest record of the subject, not by the best text or meaning match:
an older session's handoff about another project used to win. The brief form keeps what decides the next step
and drops the edge list, about half the tokens.

"What did the latest measurement show?" returned older evaluation notes first (VP-28), and project handoffs listed daily logs that never mention the project (VP-35).

The tie-break is deliberately narrow: it moves a newer note only past notes of its own type that score within 10% of it, so a latest-result question still returns the best answer when one stands out. With the reranker on, the reranker's order stands.

---

### R-VAULT-011 — Paths and routes between notes

**Requires:** R-VAULT-009

`path` connects two named notes by fewest hops; `route` answers how one area connects to another, so both ends
are search results and the path maximises strength. The thresholds were measured on eight topic pairs:
weaker routes were almost all chains of `relates-to` through general notes.

Migrated from R-VAULT-032 of the earlier specification (SRC-17).

---

### R-VAULT-012 — Note text is returned as fenced, untrusted data

Vault content is untrusted input: an agent reads it as data, never as a directive, and the markers make the
boundary visible.

Migrated from R-VAULT-020 of the earlier specification (SRC-17). The earlier `note_read` event of R-VAULT-021
is not built; a read is recorded in the query log instead (R-VAULT-023).

---

### R-VAULT-013 — Chunk vectors and the optional embedder

**Requires:** R-VAULT-005

Embedding is the one task the standard library cannot do; it runs in its own process so the client keeps no
third-party dependency, and a missing embedder degrades retrieval instead of breaking it (ADR-VAULT-2).

Migrated from R-VAULT-027 and R-VAULT-043 of the earlier specification (SRC-17). R-VAULT-044's parity rule
(every embedder within cosine 0.9999 of the reference) is kept as the embedders' design: both read the
model's published files and share one tokenizer, but no automated parity check exists in the suite.

Figures and symbols carry little meaning for the embedder and drew unrelated vector neighbours (VP-31), while formula-dense notes ranked below thinner notes for their own topic (VP-34).

Only the embedder's input changes: full-text search still matches `0.397` or `hit@1`, and reading a note returns it as written. Because the hash is over the embedded text, a chunk the rule leaves as it was keeps its vector when the rule changes.

---

### R-VAULT-014 — Hybrid seeds and the weak-match signal

**Requires:** R-VAULT-007, R-VAULT-013

A vector hit below the floor is no evidence: without it every question would seed from the nearest note
however unrelated. Similarities mean different things under different models, so every level is per model
and an index can carry its own calibration (`runtime/eval/calibrate_thresholds.py --write`).

Migrated from R-VAULT-045 of the earlier specification (SRC-17), with F-KNOW-26's calibrated weak-match
signal of the earlier definition (SRC-18).

Rank fusion treats every list's ranks alike, so after a strong full-text match it filled ranks 2–3 with vector neighbours at 0.29–0.35 that nothing supported (VP-8, VP-39: "Psion Series 3a", "QNX Photon", "OS/2 Warp 4"). An all-terms match was never flagged weak, however low its similarity (VP-3). The weak-match level is per model; `sio-vault vectors status` shows the one in effect and where it came from.

Since #35 a vector-only candidate below the weak-match level leaves the fusion when full text found a note
covering every term, and when none did, every candidate at or above the level ranks ahead of the rest, so a
strong match by meaning is not buried under one-word full-text hits. Notes the query names by title (entity
links, opt-in) are not vector-only. Pure vector retrieval (`--retrieval vector`) is unchanged. Replay of the
2026-12-21 baseline set (R-VAULT-030.C9), against the replay before the change: top-1 useful 0.339 → 0.339
(20 of 59), recall@3 0.605 → 0.621; on "Psion Series 3a", "QNX Photon" and "OS/2 Warp 4 Workplace Shell"
ranks 2–3 no longer hold vector-only notes at 0.30–0.35.

Since #38 the best similarity alone decides `weak_match` in hybrid `context`, an all-terms full-text match
included; the earlier rule that an all-terms match was never weak (`VG_WEAK`, `weakMatch: combined`) is gone,
and with it the switch. A full-text answer that covers no more than one term of a several-term query is still
flagged by R-VAULT-007.C9.

Calibration on the 2026-12-21 baseline set (`calibrate_thresholds.py --baseline`, 140 `absent` and 59 `useful`
queries, absent positive, the level with the highest Youden's J): **0.365**, precision 1.000 and recall 0.043
(6 of 140 absent queries flagged, no useful one). At the level in effect, 0.397 with enrichment keys, the same
set gives precision 0.818 and recall 0.064 (9 absent, 2 useful). On this set the best similarity barely
separates the labels (median 0.612 for absent queries, 0.553 for useful ones): no level raises recall without
precision falling below the share of absent queries (0.70). A replay at 0.365 keeps top-1 useful at 0.407 but
lowers recall@3 (0.630 → 0.613) and the replayed weak-flag recall (0.036 → 0.021), so the default was not
changed. The developer decided on #38 (2026-12-28) to keep 0.397: best similarity is not a usable absence
signal on this set, and another signal is a separate issue.

---

### R-VAULT-015 — Enrichment keys from a local model

**Requires:** R-VAULT-013

Doc2query keys give a note the words its future questions will use. They live in the index's key file, never
in the notes, and are written by a local model so note text stays private. Measured with the arctic model,
the answer appeared in the top three for 77.7 % of 233 real queries, against 72.5 % without keys.

New in this specification: the earlier one had no enrichment. F-KNOW-15 of the earlier definition (SRC-18)
asked for the capturing agent to write such questions; as built, a local model writes them.

---

### R-VAULT-016 — Capture writes and indexes in one operation

**Requires:** R-VAULT-005

Capture writes the full semantic front matter and indexes in the same operation, so the next query already
finds the note. Keywords are never guessed from text: a wrong scope is worse than none, which the warning
makes visible.

Migrated from R-VAULT-015 and R-VAULT-018 of the earlier specification (SRC-17); project inference, the
folder tag and the vocabulary-tag keywords are new.

Captures without keywords, or with the project id given as a keyword, were invisible to scoped queries (VP-40, VP-27), and the working directory's project was given to notes about another subject (VP-32). Capture now refuses the first two and takes the project from the notes it links to first.

As built (#41): the refusal comes before the existence check, so a capture without keywords is refused even when its file already exists. Tags that `KEYWORDS.md` declares still stand in for `--keywords`, so `--tags geometry` alone is enough when `geometry` is declared. The project from links needs a strict majority of the links: one link to a HackCAD note is enough, while two links split between two projects fall back to the working directory.

---

### R-VAULT-017 — Links are checked and reciprocated on write

**Requires:** R-VAULT-004

A dangling target is almost always a mistyped slug or a shell that ate `$VAR`; a strong untyped link says
nothing about how two notes relate, and expansion would cap it anyway. Reciprocal links make a strong link
navigable from both ends; removing a link never removes the other note's reciprocal, which another writer
may have meant.

Migrated from R-VAULT-016, R-VAULT-017 and R-VAULT-039 of the earlier specification (SRC-17), with the
reciprocal-link invariant of the earlier M-VAULT-2.

---

### R-VAULT-018 — Read-only areas are never written

The read-only areas hold mirrored content owned elsewhere: it can be queried, but a change must be made at its
source. The guard sits in the one write path every command uses.

Migrated from R-VAULT-019 of the earlier specification (SRC-17).

---

### R-VAULT-019 — Near-copies are refused and corrections supersede

**Requires:** R-VAULT-013

The levels were measured: at a lower refusal level legitimate follow-ups (a note's first sections plus new
material) were refused, while every real duplicate still comes back as a link-or-supersede suggestion. A
correction restates the note it replaces, so that note is no near-copy.

Migrated from R-VAULT-046 of the earlier specification (SRC-17), corrected: the levels are per model, and
the refusal is at 0.97 (bge-small) or 0.944 (arctic), not 0.95. Superseding is new.

---

### R-VAULT-020 — Editing a note and its keywords in place

**Requires:** R-VAULT-017, R-VAULT-018, R-VAULT-019

`edit` is an editor's tool: it replaces a whole note against the hash the editor read, so a concurrent change
is never overwritten. `meta` is the one-line repair for the most common capture mistake, a missing keyword.

Migrated from R-VAULT-034 and R-VAULT-038 of the earlier specification (SRC-17).

---

### R-VAULT-021 — Moving, deleting, merging and renaming terms

**Requires:** R-VAULT-018

In this vault links resolve by file name unless they spell a path, so a move that keeps the name rewrites
only path-spelled references while a rename rewrites all of them. Deleted notes go to a dated trash folder the
indexer ignores, so nothing is lost by mistake.

New in this specification: the earlier one had no reorganising commands.

---

### R-VAULT-022 — Projects: inventory, scope, inference and backfill

A project is ownership, not a topic: kept apart from keywords, it scopes project work without crowding topic
queries. Inferring it at capture time keeps new notes in reach of `--project` scopes.

New in this specification.

Project scope missed a subject's core notes filed under a predecessor or related project (VP-37) or under an id the inventory does not register (VP-41); notes tagged with a project id were invisible to `--project` (VP-33). Inbox notes without keywords or projects drop out of every scoped query (VP-7, VP-40: a keyword-less QuickXplain note missed by `--keyword cad`); the backfill proposes, the developer reviews the plan, and only then is it applied.

Followed projects are read from two optional columns of the inventory table, by their header names; for example
`| id | name | aliases | description | predecessor | related |` with the row
`| specitout | SpecItOut | sio-plugins | … | sio-legacy | vibeitout |` makes `--project specitout` also reach the
notes of `sio-legacy` and `vibeitout`, reported in `scope.projects_followed`. Only one step is followed, so a chain of
predecessors does not widen the scope without limit.

As built (#41): a note's tags that are inventory ids count as its projects when it has no `projects:` or `project:`
value, and the folder's project is kept after them, so a note under `Projects/BusyMind/` tagged `#specitout` belongs
to both rather than losing its folder's project. A change to the inventory's ids makes the next whole-vault index a
full pass (R-VAULT-005.C8), so unchanged notes pick up the new derivation.

---

### R-VAULT-023 — Query ids and relevance feedback

Only the agent that used a query's results can say which were useful, and only against what it was actually
trying to find out, which is why feedback asks for the question. The tables outlive the index: a rebuild, a
deleted index or a recreated database container never loses them (ADR-VAULT-4).

Migrated from R-VAULT-040 and R-VAULT-041 of the earlier specification (SRC-17). As built, ids and feedback
live in the query-log database, not in `query_feedback` lines of the daily log, and `vg serve` assigns no id.

A query scoped with `--project` used to show an empty keyword, so a miss caused by the project scope looked unscoped (VP-42).

---

### R-VAULT-024 — The daily event log and publishing to the app

The event log is what `sio-vault curation` and the app's monitoring read: for every expanded note it records
the link that brought it in. It is written whether or not the app runs, and it can never affect a command.

Migrated from R-VAULT-021 of the earlier specification (SRC-17) and the earlier A-VAULT-3 (telemetry writer).
As built, `read` and `node` write no `note_read` event.

---

### R-VAULT-025 — The curation report and the curator

**Requires:** R-VAULT-024

The static graph cannot say which links mislead real queries; the logs can, because they record how every
expanded note was reached. App replays are left out by default: they are not agent retrieval.

Migrated from R-VAULT-022, R-VAULT-023, R-VAULT-037 and R-VAULT-047 of the earlier specification (SRC-17).
As built, the similar band is per model, and the curator's effectiveness analysis reads the query log rather
than `query_feedback` log lines.

Backend-comparison runs replay the same queries many times: on 2026-12-14 one such run was 533 of the 936 query events curation counted, and filled its zero-result and any-term lists. Left out by default, they no longer pass for real traffic (#34). An absence report that no capture followed is a finding the vault still lacks (#39).

As built (#39). Feedback, sessions and captures are in the query-log database (R-VAULT-024), not in the daily logs,
so C9 reads it, read-only; a missing database gives an empty list and is not created. Any capture in the session
within the window answers the absence, whatever its title; the `correct_absence` figure of `feedback stats` asks
for a shared word instead. A query logged without a session cannot be tied to a capture and is listed.

---

### R-VAULT-026 — Health and inspection commands

Health and inspection are read-only. `sql` checks the statement before running it and runs it on a read-only
connection, so a gap in either check is covered by the other.

Migrated from R-VAULT-035 and R-VAULT-036 of the earlier specification (SRC-17).

---

### R-VAULT-027 — The index store: SQLite or PostgreSQL

SQLite needs nothing running and ships with Python; PostgreSQL is offered for a developer who prefers a
server, through the same `Db` interface and a client written on the standard library (ADR-VAULT-1).

Migrated from ADR-1 and the earlier A-VAULT-2 (SQLite + FTS5 in WAL mode) of the earlier specification
(SRC-17); the PostgreSQL store is new.

---

### R-VAULT-028 — The HTTP API and the watcher

The CLI hosts the API and the app connects, the opposite direction from telemetry. It is loopback only: the
vault holds private material and there is no remote surface to protect with authentication. The standard
library has no file-event API, so the watcher polls.

Migrated from R-VAULT-033 of the earlier specification (SRC-17), with the earlier A-VAULT-1's `vg serve`.

---

### R-VAULT-029 — Configuration resolution

One resolver (`runtime/specitout/config.py`) is shared by `sio-vault` and the issue and specification client
`sio`, so the app, the CLI and the skills all read the same file. Only the vault's keys are specified here.

---

### R-VAULT-030 — Retrieval changes are measured: proposals and the evaluation harness

Every constant in the query engine carries the measurement that set it. The ledger collects what analyses
propose, so a finding raised again aggregates instead of piling up; the harness is the evaluation tooling
behind both and is specified only as one group here.

Migrated from R-VAULT-028 of the earlier specification (SRC-17) and F-KNOW-13 of the earlier definition
(SRC-18). As built, the data set is generated by a local model rather than drawn from a frozen
twelve-question set.

The generated question set (C5) measures retrieval on questions a model wrote. The baseline set (C7) measures it on questions agents actually asked, labelled by their own feedback, so a ranking change is judged by the queries it would have helped or hurt. The replay runs as `agent:compare`, which curation leaves out (R-VAULT-025.C8), and logs nothing.

As built (#34), a set's `absent` label records what the vault held when the query ran. A capture often follows such a query, so a replay against today's index finds many of them answered, and the weak flag's recall over them is low by construction; compare replays of one set against each other, never against the figures recorded at query time.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.11.2 | 2026-12-28 | as built (#39): search --hybrid leaves handoff questions to recency; absent_not_captured reads the query-log database, counts and limits; tests named |
| 0.11.1 | 2026-12-28 | level stays 0.397; the baseline calibration reports and changes nothing without --write (#38) |
| 0.10.10 | 2026-12-21 | as built (#41): capture refuses missing keywords (memory and trouble too) and project-id keywords before the existence check; project from links needs a strict majority, projectInferred is {project, source, hint}; tags that are inventory ids are projects followed by the folder's; an inventory id change forces a full pass |
| 0.10.9 | 2026-12-21 | as built (#40): followed projects (one step, scope.projects/projects_followed), unregistered_projects in doctor, keyword-is-project warning and project handoff daily-log tests named; as built (#40): a brief context answer keeps the answer's scope and warning |
| 0.10.8 | 2026-12-21 | as built (#38): weak_match by the best similarity alone, an all-terms match included (R-VAULT-014.C4), VG_WEAK removed; calibrate_thresholds.py --baseline (C12, level 0.365 measured, default kept at 0.397 pending the developer); policies name sio-vault vectors status instead of a level (R-VAULT-002.C13) |
| 0.10.7 | 2026-12-21 | as built (#37): latest-result tie-break in search and hybrid context, within a fusion tier; embedded text without symbol tokens, formula-dense chunks behind heading and summary, hash over the embedded text with a rule version; TC-4 and TC-6 name their tests |
| 0.10.6 | 2026-12-21 | as built (#36): C1 names the whole-token exception of C15; TC-5 names the tests of C13-C15; prose says why field weights alone did not rank titles first |
| 0.10.5 | 2026-12-21 | as built (#35): vector-only seeds below the weak level dropped beside an all-terms match (entity-named notes excepted); strong candidates first when none covers every term; TC-5 names the tests |
| 0.10.4 | 2026-12-21 | as built (#34): baseline set and replay options, defaults and figures; project scope as a list; compare-actor and project-scope tests named; A-VAULT-6 provides the replay |
| 0.10.0 | 2026-12-20 | #34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42) |
| 0.5.1 | 2026-12-14 | audit (#12): test cases name the tests that verify them |
| 0.5.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21) |
| 0.4.1 | 2026-12-14 | as built (#3): vault agents declare effort (R-VAULT-002 C11) |
| 0.2.0 | 2026-11-29 | Page created |
| 0.11.1 | 2026-12-28 | level stays 0.397; the baseline calibration reports and changes nothing without --write (#38) |
| 0.10.10 | 2026-12-21 | as built (#41): capture refuses missing keywords (memory and trouble too) and project-id keywords before the existence check; project from links needs a strict majority, projectInferred is {project, source, hint}; tags that are inventory ids are projects followed by the folder's; an inventory id change forces a full pass |
| 0.10.9 | 2026-12-21 | as built (#40): followed projects (one step, scope.projects/projects_followed), unregistered_projects in doctor, keyword-is-project warning and project handoff daily-log tests named; as built (#40): a brief context answer keeps the answer's scope and warning |
| 0.10.8 | 2026-12-21 | as built (#38): weak_match by the best similarity alone, an all-terms match included (R-VAULT-014.C4), VG_WEAK removed; calibrate_thresholds.py --baseline (C12, level 0.365 measured, default kept at 0.397 pending the developer); policies name sio-vault vectors status instead of a level (R-VAULT-002.C13) |
| 0.10.7 | 2026-12-21 | as built (#37): latest-result tie-break in search and hybrid context, within a fusion tier; embedded text without symbol tokens, formula-dense chunks behind heading and summary, hash over the embedded text with a rule version; TC-4 and TC-6 name their tests |
| 0.10.6 | 2026-12-21 | as built (#36): C1 names the whole-token exception of C15; TC-5 names the tests of C13-C15; prose says why field weights alone did not rank titles first |
| 0.10.5 | 2026-12-21 | as built (#35): vector-only seeds below the weak level dropped beside an all-terms match (entity-named notes excepted); strong candidates first when none covers every term; TC-5 names the tests |
| 0.10.4 | 2026-12-21 | as built (#34): baseline set and replay options, defaults and figures; project scope as a list; compare-actor and project-scope tests named; A-VAULT-6 provides the replay |
| 0.10.0 | 2026-12-20 | #34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42) |
| 0.5.1 | 2026-12-14 | audit (#12): test cases name the tests that verify them |
| 0.5.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21) |
| 0.4.1 | 2026-12-14 | as built (#3): vault agents declare effort (R-VAULT-002 C11) |
| 0.2.0 | 2026-11-29 | Page created |
