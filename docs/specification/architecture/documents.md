---
title: "Architecture: Documents tool (sio-docs)"
spec_version: 0.7.1
status: draft
updated: 2026-12-16
page_id: ARCH.DOCS
---

# Architecture: Documents tool (sio-docs)

The documents tool is one standard-library module, `shared/lib/sio_docs.py`, with `shared/lib/sio_pages.py` for
tiers built from page plans; the `sio` runtime adds two read-only clients. The elements below divide the module by
responsibility: the command line (A-DOCS-1), the item engine (A-DOCS-2), the site compiler and checker
(A-DOCS-3), the tier graph (A-DOCS-4), the page-plan site (A-DOCS-5), and the specification and docs-page
clients (A-DOCS-6, A-DOCS-7). The stored entities are the item folder, the change record, the change set, the
configuration `.specitout/docs.json` and the ledger record.

#### A-DOCS-1 — Documents tool command line

The commands people and agents run; one entry point, `shared/lib/sio_docs.py`, over the sibling modules `sio_items.py`, `sio_changes.py`, `sio_tiers.py`, `sio_build.py` and `sio_ledger.py`, shipped by every plugin (IMPL.DOCS).

**Realizes.** F-DOCS-1, F-DOCS-2, F-DOCS-3, F-DOCS-6, F-DOCS-8, F-DOCS-10 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: the launchers `sio-docs` (SpecItOut) and `vio-docs` (VibeItOut), which run `shared/lib/sio_docs.py` (the entry point: the authoring, release, reading and promote commands, the ledger dispatch, the parser and `main`; it imports the other modules and re-exports their public names for importers such as `lifecycle.py` and `promote.py`) with `--root <project>` (default `.`) |
| P2 | provides: the commands `build`, `check`, `map`, `coverage`, `show`, `changes`, `new`, `draft`, `record`, `release`, `collapse`, `lens`, `suspects`, `repin`, `locate`, `order`, `ledger record&#124;status&#124;diff&#124;page`, `promote` and `rename` (`main` and the `cmd_*` functions) |
| U1 | uses A-DOCS-2 — read, change and replay items |
| U2 | uses A-DOCS-3 — build and check the site |
| U3 | uses A-DOCS-4 — pins, suspects and prerequisite order |
| K1 | The command line MUST use the Python standard library only. |
| K2 | A refused command MUST stop with a message naming the item or option and a non-zero exit status, writing nothing. |
| K3 | `sio_docs.py` MUST stay the only file the launchers run, and the sibling modules MUST import one another without cycles (`sio_items`, `sio_changes`, `sio_tiers`, `sio_build`, `sio_ledger`, `sio_docs`, in that order). |
| D1 | owns: change sets (`changes/<version>.md`), `VERSION`, ledger records and the status page |

---

#### A-DOCS-2 — Item engine

The format itself: how an item is read, hashed, changed and replayed.

**Realizes.** F-DOCS-1, F-DOCS-2 · **Level.** module

| | Statement |
|---|---|
| P1 | provides, in `shared/lib/sio_items.py`: `parse_fm`, `dump_fm`, `parse_clauses`, `dump_clauses`, `State`, `Item` and `state_hash` |
| P2 | provides: `clause_ops`, `make_cr` and `apply_cr` (`shared/lib/sio_changes.py`), `replay` and `state_at` (an item as of a version; `shared/lib/sio_tiers.py`) |
| P3 | provides, in `shared/lib/sio_tiers.py`: `load_project`, `load_tier`, `find_item`; and `tracked_files` (`sio_items.py`) |
| K1 | Applying a change record MUST verify its base and result hashes and every removed line. |
| D1 | owns: item folders, `base.md` and `CR-<n>.md` files (M-DOCS-1, M-DOCS-2) |

---

#### A-DOCS-3 — Site compiler and checker

Turns Tier A into the site and checks that the two agree.

**Realizes.** F-DOCS-4, F-DOCS-5 · **Level.** module

| | Statement |
|---|---|
| P1 | provides, in `shared/lib/sio_build.py`: `build_tier`, `render_item`, `merge_history`, `diagram`, `build_site_config`, `write_site_requirements` and `write_map` |
| P2 | provides: `check_tier` (`shared/lib/sio_build.py`) |
| U1 | uses A-DOCS-2 — item states, replay and states at a version |
| U2 | uses A-DOCS-5 — tiers built from page plans |
| U3 | uses A-DOCS-4 — upstream items for citation checks |
| K1 | The generated docs folder and `mkdocs.yml` MUST be written only by `build`. |
| K2 | The check MUST rebuild into a scratch folder and compare, never trust the generated docs folder. |
| D1 | owns: the generated `docs/`, `mkdocs.yml`, a first `requirements.txt` and `primer/map.md` |

---

#### A-DOCS-4 — Tier graph

Citations between items and tiers: what cites what, and what changed since.

**Realizes.** F-DOCS-6, F-DOCS-7 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `upstream_tiers`, `upstream_index`, `current_pins` and `pins_of` (`shared/lib/sio_tiers.py`), `suspects_of` and `repin_item` (`shared/lib/sio_docs.py`) |
| P2 | provides, in `shared/lib/sio_build.py`: `requires_order`, `requires_cycles` and `required_by` |
| U1 | uses A-DOCS-2 — load upstream tiers and replay items to a pin |
| K1 | An upstream tier in another repository MUST be read there, never copied. |
| D1 | owns: the derived `pins` key of every item |

---

#### A-DOCS-5 — Page-plan site

The design tier's site, assembled from an outline and page plans instead of slots.

**Realizes.** F-DOCS-9 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `sio_pages.Site` (`build`, `check`, `coverage`) and `outline_to_nav` (`shared/lib/sio_pages.py`) |
| U1 | uses A-DOCS-2 — the tier's items and their states |
| K1 | The page-plan site MUST be imported only for a tier with `"pages": "plans"`. |
| K2 | The page-plan site MUST use the Python standard library only. |

---

#### A-DOCS-6 — Specification client

Part of the `sio` runtime; reads any specification published in this format.

**Realizes.** F-DOCS-11 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `sio spec version&#124;changes&#124;pages&#124;page&#124;requirement&#124;search&#124;references` (`runtime/specitout/spec/client.py`, dispatched by `runtime/specitout/sio.py`) |
| K1 | The specification client MUST read a specification's compiled `docs/`, never its Tier A. |
| K2 | The specification client MUST return summaries without page bodies, except for `page` and `requirement`. |

---

#### A-DOCS-7 — Docs-page client

Reads one section of one page of an implementation site from its `docs` branch.

**Realizes.** F-DOCS-11 · **Level.** module

| | Statement |
|---|---|
| P1 | provides: `sio docs page` (`runtime/specitout/docs/client.py`) |
| U1 | uses A-DOCS-6 — front-matter and fenced-code parsing |
| K1 | The docs-page client MUST read through git (`rev-parse`, `cat-file`, `show`) without a checkout. |

## Stored entities

#### M-DOCS-1 — Item folder

The unit of the format (policy spec-format).

| | Statement |
|---|---|
| F1 | id: string · key — the folder's name, matching the tier's `id_pattern` |
| F2 | primary: file — the collection's clause file (`requirement.md`, `element.md`, `entity.md`, `decision.md`, …): front matter and clauses |
| F3 | prose: file — `prose.md`, the readers' text |
| F4 | tracked: files — test cases, use cases, mockups and other files with the tier's tracked suffixes |
| F5 | base: file — `base.md`, the item before its first recorded change, as one bundle |
| F6 | status: enum — `draft`, `active`, `retired` or `removed` |
| F7 | version: string — `pending`, or the version of the item's last change |
| F8 | rev: int — the number of change records |
| F9 | hash: string — the content hash, 12 hexadecimal digits |
| F10 | pins: list — `<tier>@<version>` per upstream tier (and its own tier after a repin) |
| F11 | aliases: list — former IDs, kept by a rename |
| F12 | page: string — a page ID (or a path ending `.md`); `slot` and `order` place it on the page |
| R1 | records: → M-DOCS-2 (0..*) — its change records, `CR-1.md` to `CR-<n>.md` |
| I1 | `rev` MUST equal the number of change records, numbered 1 to n. |
| I2 | `base.md` followed by the change records MUST replay to the current files. |
| I3 | A `.draft/` folder inside it holds an open draft, never part of the item's state. |

---

#### M-DOCS-2 — Change record

Written only by `record`, `rename` and `promote`; never edited.

| | Statement |
|---|---|
| F1 | id: string · key — `<ID>.CR-<n>` |
| F2 | target: string — the item's ID |
| F3 | kind: enum — `additive`, `revision`, `correction`, `clarification`, `editorial` or `retire` |
| F4 | version: string — `pending` until a release stamps it |
| F5 | date: date — when it was recorded |
| F6 | issue: string — the issue, when given |
| F7 | summary: string — one line |
| F8 | pins: list — the upstream pins when it was recorded |
| F9 | renamed: string — the former ID, on a rename record |
| F10 | from: string — the content hash it applies to |
| F11 | to: string — the content hash it produces |
| F12 | clauses: text — the `## Clauses` operations |
| F13 | files: text — the `## Files` unified diffs |
| R1 | release: → M-DOCS-3 (0..1) — the change set of its version |
| I1 | A change record MUST apply only to a state whose hash is `from`, and MUST produce `to`. |

---

#### M-DOCS-3 — Change set

One per release; the source of the generated change history.

| | Statement |
|---|---|
| F1 | version: string · key — the file name, `changes/<version>.md` |
| F2 | date: date — the release date |
| F3 | pages: list — the pages of the items the release changed |
| F4 | issues: list — the issues released, when given |
| F5 | summary: text — the body |
| I1 | The newest change set's version MUST equal the tier's `VERSION`. |

---

#### M-DOCS-4 — Documents configuration

Written by initialization from the tier templates (R-DOCS-029).

| | Statement |
|---|---|
| F1 | docs: path — the generated docs folder, default `docs` |
| F2 | site: path — the hand-written site file, default `site.yml` |
| F3 | mkdocs: path — the generated site configuration, default `mkdocs.yml` |
| F4 | generator: enum — `zensical` (default) or `mkdocs` |
| F5 | tiers: map — tier name → tier entry; the first tier is the default of every command |
| F6 | tier.source: path — the tier's source folder |
| F7 | tier.docs_prefix: path — the tier's folder inside the generated docs |
| F8 | tier.collections: map — collection → `dir`, `file`, `heading`, `render`, `render_files`, `template`, `prefix`, `letters`, `view` |
| F9 | tier.page_version_key: string — the narrative pages' version key |
| F10 | tier.upstream: list — upstream tiers, a name or `{tier, repository, name}` |
| F11 | tier.pages: enum — `plans` for a page-plan tier |
| F12 | tier.options: keys — `narrative`, `joiner`, `id_pattern`, `ref_pattern`, `external_prefixes`, `tracked`, `tracked_binary`, `labels`, `render_retired`, `title` |
| F13 | ledger: object — `dir`, `spec`, `spec_tier`, `collections`, `site`, `status_page` |
| R1 | ledger records: → M-DOCS-5 (0..*) — the records in the ledger's `dir` |
| I1 | The documents tool MUST resolve every location from this file, `.specitout/docs.json` at the project root. |

---

#### M-DOCS-5 — Ledger record

The implementation's memory of what it built (policy docs-sites).

| | Statement |
|---|---|
| F1 | requirement: string · key — the requirement's ID; the file is `<dir>/<R-ID>.md` |
| F2 | title: string — the requirement's title |
| F3 | status: enum — `in-progress`, `implemented`, `partial` or `removed` |
| F4 | version: string — the requirement version processed |
| F5 | date: date — of the latest entry |
| F6 | issue: string — of the latest entry, when given |
| F7 | history: table — `Version &#124; Date &#124; Status &#124; Issue &#124; Change in the code &#124; Pages`, newest first |
| I1 | A ledger record MUST be written only by `ledger record`. |

## Decisions

#### ADR-DOCS-1 — Flat front matter and a standard-library tool

**Context.** The tool ships inside three plugins and runs wherever an agent works.

**Decision.** D1.

**Consequences.** C1; any key is a scalar or a list.

| | Statement |
|---|---|
| D1 | Item front matter is a flat subset of YAML — scalars and one-line lists — read and written by the tool itself, which uses the Python standard library only. |
| O1 | rejected: full YAML through a library — a dependency wherever the tool runs, and nested structures an agent could write but the tool could misread. |
| C1 | Nested configuration (a tier's collections) lives in `.specitout/docs.json`, never in items. |

---

#### ADR-DOCS-2 — Changes keyed by clause label and checked by hash

**Context.** Downstream work reads changes, not pages.

**Decision.** D1.

**Consequences.** C1, C2.

| | Statement |
|---|---|
| D1 | A change record addresses clauses by label and records the content hash it applies to and the one it produces; applying it checks both hashes and every removed line. |
| O1 | rejected: line-numbered patches of the clause file — they break when clauses move and do not say which obligation changed. |
| O2 | rejected: git history as the record — not readable item by item, and lost when a tier moves to another repository. |
| C1 | A record written against another state is refused rather than misapplied. |
| C2 | `changes` and `ledger diff` state exactly which clauses changed between two versions. |

---

#### ADR-DOCS-3 — A new item is new at its first release

**Context.** Issue #3: items created through `sio change start --new` and recorded before their first release failed `check` after release.

**Decision.** D1.

**Consequences.** C1.

| | Statement |
|---|---|
| D1 | The first release of an item drops the `base.md` and change records recorded while it was pending. |
| O1 | rejected: keeping the pre-release records — a record cannot express the release's status change from draft to active, so the chain would never replay to the released item. |
| C1 | Items released with such records by an older tool fail the check with drift; `collapse` repairs them. |

---

#### ADR-DOCS-4 — Pending implementation work is computed

**Context.** Implementations lag the specification.

**Decision.** D1.

**Consequences.** C1.

| | Statement |
|---|---|
| D1 | The ledger stores only what was implemented and at which requirement version; outdated and unstarted requirements are computed from it and the specification. |
| O1 | rejected: a stored to-do list — it goes stale at every specification release. |
| C1 | `ledger status --pending` and `ledger diff` read nothing from the code. |

---

#### ADR-DOCS-5 — Zensical builds the generated mkdocs.yml

**Context.** The project standardised on Zensical as MkDocs' replacement (SRC-1).

**Decision.** D1.

**Consequences.** C1.

| | Statement |
|---|---|
| D1 | Sites are built with Zensical by default, reading the `mkdocs.yml` that `build` generates from `site.yml`; a project may keep MkDocs with `"generator": "mkdocs"`. |
| O1 | rejected: generating a Zensical-only configuration — existing MkDocs configurations and their Markdown extensions keep working unchanged. |
| C1 | Only the plugins Zensical replaces run; any other plugin is flagged by a TODO line in the first `requirements.txt`. |

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.7.1 | 2026-12-16 | as audited (#23): names the module that holds each function after the splits (node_detail in query_context.py; dump_fm in sio_items.py; sio_docs.py an entry point over sibling modules) |
| 0.5.3 | 2026-12-14 | as built (#14): the engine is split into sio_items, sio_changes, sio_tiers, sio_build and sio_ledger beside the sio_docs.py entry point |
| 0.2.0 | 2026-11-29 | Page created |
| 0.5.3 | 2026-12-14 | as built (#14): the engine is split into sio_items, sio_changes, sio_tiers, sio_build and sio_ledger beside the sio_docs.py entry point |
| 0.2.0 | 2026-11-29 | Page created |
