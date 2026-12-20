---
title: "Documents tool (sio-docs)"
impl_version: 0.2.0
status: draft
updated: 2026-11-29
page_id: IMPL.DOCS
---

# Documents tool (sio-docs)

Realizes **A-DOCS-1** to **A-DOCS-7**; stores **M-DOCS-1** to **M-DOCS-5**; requirements R-DOCS-001 – R-DOCS-032.

## Modules

| Module | Element | Responsibility |
|---|---|---|
| `shared/lib/sio_docs.py` | A-DOCS-1, A-DOCS-4 | The entry point (716 lines): the authoring, release, reading, suspects and promote commands (`cmd_*`), the ledger dispatch and the `argparse` command line (`main`). Star-imports the five modules below (one import each, no second explicit list) and so re-exports their public names, so importers (`lifecycle.py`, `promote.py`, the tests) still say `sio_docs.<name>` |
| `shared/lib/sio_items.py` | A-DOCS-2 | The item format (250 lines): front matter, clauses, `State`, `Item`, `state_hash`, tracked files, the `base.md` bundle |
| `shared/lib/sio_changes.py` | A-DOCS-2 | Change records (279 lines): `word_diff`, clause operations, `udiff`/`upatch`, `make_cr`/`parse_cr`/`apply_cr` |
| `shared/lib/sio_tiers.py` | A-DOCS-2, A-DOCS-4 | Tiers (240 lines): `Tier`, project and tier loading, upstream tiers and pins, `load_items`, `replay`, `state_at`, `never_released`, change sets |
| `shared/lib/sio_build.py` | A-DOCS-3 | Build and check (584 lines): `render_item`, the page plan, history merge, diagrams, `build_tier`, the site configuration, `check_tier`, the `requires` order |
| `shared/lib/sio_ledger.py` | A-DOCS-1 | The implementation ledger (175 lines): `ledger_*` and `cmd_ledger` |
| `shared/lib/sio_pages.py` | A-DOCS-5 | `Site`: a tier assembled from `outline.md` and page plans (the design tier), its templates, links, mockups, flows, check and coverage; imported on demand by `pages_module()` |
| `shared/lib/sio_mockups.py` | A-DOCS-5 | A mockup or an exemption per screen (R-DOCS-030): `tier_pack` (the pack from the tier's `docs.json` entry), `mockup_file` (what `{{mockup}}` renders), `exemption`, `check_item` (the check errors) and `coverage` (the warnings and the counts line); called by `Site.check` and `Site.coverage` |
| `shared/lib/sio_mockups_cmd.py` | A-DOCS-1, A-DOCS-5 | `sio-docs mockups` (R-DOCS-031): `cmd_list` (every screen's state as JSON), `cmd_exempt` (`mockup: none — <reason>` on named or missing screens: checks everything first, a released screen is recorded `editorial`, an open draft is edited and recorded, a never-released screen is edited in place; never releases) and `cmd_pack` (writes `mockups.pack` into `docs.json`; imports `mockitdown.packs.registry` when it can to check the pack). `record_change` is passed in by `sio_docs.py` (it would be an import cycle) |
| `shared/lib/sio_mockitdown_site.py` | A-DOCS-3 | The mockitdown extension and fence in the generated site configuration (R-DOCS-032): `add_mockitdown` (line-based edit of the site file's text, `None` for an inline shape), `warnings` (the `default_pack` difference, the inline shape, a `requirements.txt` without mockitdown); `sio_build.design_pack` finds the design tier and its pack, `build_site_config` calls `add_mockitdown` unless the file mentions `mockitdown`, `write_site_requirements(mockitdown=True)` adds `mockitdown[markdown]>=0.5,<0.6` to a first `requirements.txt`; `Site.coverage` adds `warnings` |
| `runtime/specitout/spec/client.py` | A-DOCS-6 | `sio spec`: reads a compiled specification `docs/` (version, changes, pages, page, requirement, search, references) |
| `runtime/specitout/docs/client.py` | A-DOCS-7 | `sio docs page`: one page or section from the `docs` branch through git |
| `runtime/specitout/sio.py` | A-DOCS-6, A-DOCS-7 | the `spec` and `docs` parser groups and their dispatch in `run`; the one-JSON-document output contract (R-DOCS-027.C10) |
| `shared/templates/docs.{definition,design,specification}.json`, `shared/templates/{definition,design,specification}/` | — | the tier configurations and starting folders copied by initialization (R-DOCS-029) |

The launchers `sio-docs` (SpecItOut) and `vio-docs` (VibeItOut) source the plugin's `_py.sh` and run
`$PLUGIN_ROOT/lib/sio_docs.py`; both plugins ship the same files from `shared/`. The modules import one another
in one direction (`sio_items` ← `sio_changes` ← `sio_tiers` ← `sio_build`, `sio_ledger` ← `sio_docs`), as plain
sibling imports with no cycles; the file names contain no `sio-docs`, so the VibeItOut command renaming leaves them alone.

## Key symbols

| Symbol | What it does | Requirements |
|---|---|---|
| `parse_fm` / `dump_fm`, `_scalar_out`, `_NEEDS_QUOTE` | the flat front matter (ADR-DOCS-1) | R-DOCS-001 |
| `parse_clauses` / `dump_clauses`, `CLAUSE` | clause lines, continuations, note clauses | R-DOCS-002 |
| `State`, `Item`, `tracked_files`, `BINARY_MARK`, `state_hash`, `normative_meta` | an item's state and its 12-digit hash | R-DOCS-003 |
| `dump_bundle` / `parse_bundle` | `base.md` | R-DOCS-005.C5 |
| `clause_ops`, `word_diff`, `udiff`, `make_cr` | write a change record | R-DOCS-006 |
| `apply_clause_ops`, `upatch`, `apply_cr`, `replay`, `state_at` (`sio_tiers`), `ApplyError` | verify and replay (ADR-DOCS-2) | R-DOCS-007 |
| `cmd_new`, `cmd_draft`, `record_change`, `cmd_record` | create, draft and record | R-DOCS-004, R-DOCS-005 |
| `release_tiers`, `release_tier`, `never_released` (`sio_tiers`), `collapse_history`, `cmd_collapse` | releases and the first-release collapse (ADR-DOCS-3) | R-DOCS-008 – R-DOCS-010 |
| `build_tier`, `page_items`, `render_item`, `item_heading`, `page_history_rows`, `merge_history`, `render_changes_table`, `diagram`, `write_docs` | the compiled pages | R-DOCS-011, R-DOCS-012 |
| `build_site_config`, `write_site_requirements` | `mkdocs.yml` and the first `requirements.txt` (ADR-DOCS-5) | R-DOCS-013 |
| `check_tier`, `requires_cycles` | the check | R-DOCS-014, R-DOCS-015 |
| `agent_view`, `cmd_show`, `cmd_lens`, `cmd_changes`, `write_map`, `cmd_locate`, `requires_order`, `cmd_order` | reading | R-DOCS-016, R-DOCS-017 |
| `upstream_tiers`, `upstream_index`, `current_pins`, `last_change`, `suspects_of`, `repin_item`, `cmd_repin` | pins and suspects | R-DOCS-018 – R-DOCS-020 |
| `cmd_rename`, `_id_sub`, `_rewrite`, `_mentions`, `cmd_promote` | renames and promotion | R-DOCS-021, R-DOCS-022 |
| `ledger_cfg`, `ledger_spec`, `item_version_at`, `ledger_state`, `cmd_ledger` | the ledger (ADR-DOCS-4) | R-DOCS-025, R-DOCS-026 |
| `sio_pages.Site` (`_homes`, `select`, `expand`, `evaluate`, `value`, `link`, `mockup`, `flowchart`, `render_plan`, `check`, `check_mockup`, `check_flow`, `coverage`), `outline_to_nav` | the page-plan site | R-DOCS-023, R-DOCS-024 |
| `spec.client.resolve_spec_dir`, `changes`, `pages`, `page`, `requirement`, `search`, `references`, `resolve_reference`, `split_alias` | `sio spec` | R-DOCS-027 |
| `docs.client.page`, `_commit`, `_section` | `sio docs page` | R-DOCS-028 |

## Data flow

```mermaid
flowchart LR
  cfg[".specitout/docs.json<br/>M-DOCS-4"] --> load[load_tier · load_items]
  items["item folders<br/>M-DOCS-1"] --> load
  load --> draft[draft → .draft/]
  draft --> rec[record_change → CR-n.md<br/>M-DOCS-2]
  rec --> items
  load --> rel[release_tier → changes/v.md, VERSION<br/>M-DOCS-3]
  rel --> items
  load --> build[build_tier]
  narr[narrative pages<br/>slots · page_id] --> build
  build --> docs[docs/]
  site[site.yml] --> cfgout[build_site_config → mkdocs.yml, requirements.txt]
  load --> check["check_tier: replay · hashes · refs · rebuild into .tt-check · nav"]
  load --> tiers["upstream_tiers · suspects_of · repin"]
  load --> ledger[cmd_ledger → ledger/R-ID.md<br/>M-DOCS-5]
  docs -. published .-> client[sio spec · sio docs page]
```

A change runs `draft` → edit `.draft/` → `record` → `release` → `build` → `check`. `record` writes `base.md` on
the first change and `CR-<n>.md`, then rewrites the primary file; `release` stamps pending records and items,
writes the change set and `VERSION`. `build` replays nothing for the current site (items are read as they are);
`build --at` and `changes` replay with `state_at`. `check` replays every item from `base.md`, rebuilds the tier
into `.tt-check/` and compares byte for byte with `docs/`.

A tier with `"pages": "plans"` takes a different branch inside `build_tier` and `check_tier`: `site_of(t)` builds
a `sio_pages.Site` with the upstream tiers (and, when they share the site, their items' pages for links), and
its `build()` and `check()` replace the slot rendering and the citation and navigation checks.

## Configuration

`.specitout/docs.json` (M-DOCS-4) at the root named by `--root`: `docs`, `site`, `mkdocs`, `generator`, the
`tiers` (the first is every command's default tier) and the `ledger` block. In this repository the tiers are
`definition`, `specification` and `implementation` (no collections), all under one `site.yml`, with the ledger at
`implementation/ledger` and the status page in `implementation/narrative`.

## Files written

| File | Written by |
|---|---|
| `<item>/requirement.md` (or the collection's file), `prose.md` | `new`, `record`, `release`, `rename`, `repin`, `collapse`, `promote` |
| `<item>/.draft/` | `draft` (deleted by `record`) |
| `<item>/base.md`, `<item>/CR-<n>.md` | `record` (and `rename`, `promote` through `record_change`); deleted by a first release and `collapse` |
| `<source>/changes/<version>.md`, `<source>/VERSION` | `release` |
| `<docs>/<prefix>…`, `<source>/primer/map.md` | `build` (`map` writes the map alone) |
| `mkdocs.yml`, `requirements.txt` (only if missing) | `build` |
| `<root>/.tt-check/` | `check` (removed after the comparison) |
| `<ledger dir>/<R-ID>.md`, `<site>/requirements-status.md` | `ledger record`, `ledger page` |
| narrative pages | `rename --text` only |

## Error handling

Refusals are `SystemExit` with a message (exit status 1, message on standard error), raised before anything is
written — except `new`, which removes the folder it created when the area check fails. `ApplyError` from replay
is caught by `check` and reported as `replay failed`; `collapse` turns it into a refusal. `check` collects every
problem and exits 1 when there is any. The `sio` clients raise `IssueError`, which `sio.main` prints as
`{"error": …}` with exit 1; usage errors exit 2.

## Tests

| Test | Covers |
|---|---|
| `SpecItOut/tests/test_first_release.py` | new, draft, record, first release, collapse, drift hint (R-DOCS-004, -005, -007, -008, -010) |
| `SpecItOut/tests/test_pins.py` | pins, suspects within and across tiers, repin, locate, release tier choice (R-DOCS-017 – R-DOCS-020, R-DOCS-008, -009) |
| `SpecItOut/tests/test_rename.py` | rename, aliases, area codes (R-DOCS-004.C5, R-DOCS-015.C3, R-DOCS-021) |
| `SpecItOut/tests/test_design_tier.py` | the page-plan site and its check (R-DOCS-023, R-DOCS-024, R-DOCS-030, R-DOCS-003) |
| `SpecItOut/tests/test_mockups_cmd.py` | the mockups list, exempt and pack, with a 131-screen tier (R-DOCS-031) |
| `SpecItOut/tests/test_init_design.py` | the tier templates in each layout (R-DOCS-013, R-DOCS-029) |
| `VibeItOut/tests/test_vibe.py` (`DesignTier`, `AdoptExisting.test_02_adopt`, `VibeFlow.test_07…`) | links to the definition, the ledger status page, requirements.txt, check failures (R-DOCS-013, -014, -023 – -026) |
| `runtime/tests/test_spec_client.py`, `runtime/tests/test_spec_references.py` | `sio spec` (R-DOCS-027) |
| `runtime/tests/test_issues_spec124.py` (`TestDocsPage`) | `sio docs page` (R-DOCS-028) |

The SpecItOut tests are scripts (`python3 SpecItOut/tests/test_pins.py`), each printing one `ok`/`FAIL` line per
expectation; the runtime and VibeItOut tests are `unittest`. Many clauses have no automated test yet; their test
cases say so.

## Known debt

- `parse_clauses` accepts only digit labels (`[A-Z]{1,3}\d+`), while the design policy inserts steps as `S3a`
  and `sio_pages` accepts a letter suffix: such a line is read as a note clause `N<k>` (R-DOCS-002).
- `Site.coverage` warns about unserved features only for bare `F-<n>` IDs, so area-coded features
  (`F-AREA-n`) are never reported (R-DOCS-024.C7).
- `coverage` prints the warning count without the `maturity:` and `mockups:` lines (they are counts, not warnings).
- A screen with no mockup and no exemption is a check error only when the tier names a pack; a `mockups` object without a `pack` counts as naming none (R-DOCS-030.C1, C4, C5).
- `mockups exempt` never overwrites: a screen with an exemption, an invalid `mockup:` value or a mockup in its open draft is refused with the others unwritten; re-running `--missing` finds nothing and changes nothing. `mockups pack` writes `docs.json` with `ensure_ascii=False`, two-space indentation, and the file's trailing newline; `pack_checked` is false when `mockitdown` cannot be imported or its pack registry call fails (R-DOCS-031.C6).
- An upstream `{"tier": "specification", …}` is looked up as the tier `spec`, so a federated project whose
  specification tier is named `specification` is skipped (R-DOCS-018.C1).
- `release` stamps every pending item of the tier, including another session's unfinished items.
- `sio spec search --area` accepts only `app`, `process` and `meta`, the earlier specification's parts.
- `render_item` matches `FIELD` against each clause without using the result; `next_label` is unused.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
| 0.2.1 | 2026-12-14 | `sio_docs.py` split into `sio_items`, `sio_changes`, `sio_tiers`, `sio_build`, `sio_ledger` (#14) |
| 0.0.17 | 2026-12-16 | `sio_docs.py` imports each sibling once (star) (#25) |
| 0.0.18 | 2026-12-20 | `sio_mockups.py`: a mockup or an exemption per screen (#26) |
| 0.0.19 | 2026-12-20 | `sio_mockitdown_site.py`: mockitdown in the generated site configuration and `requirements.txt` (#28) |
