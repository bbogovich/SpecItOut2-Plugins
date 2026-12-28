---
title: Change history
spec_version: 0.1.0
status: approved
updated: 2026-01-01
page_id: META.CHANGES
---

# Change history

Every version, newest first, with every page it changed. Generated from `changes/` by `vio-docs build`.

| Version | Date | Pages | Summary |
|---|---|---|---|
| 0.11.3 | 2026-12-28 | `PLUG.1` | As built (#45): the OpenCode adapter works from the session's folder that OpenCode reports, and expands ~ (R-PLUG-024.C3) |
| 0.11.2 | 2026-12-28 | `ARCH.VAULT`, `VAULT.1` | As built (#39): search --hybrid for capture checks, absent_not_captured in curation, tests named |
| 0.11.1 | 2026-12-28 | `VAULT.1` | Weak-match level stays 0.397 after the baseline calibration (#38) |
| 0.11.0 | 2026-12-28 | `ARCH.PLUG`, `ARCH.VIBE`, `PLUG.1`, `VIBE.1` | OpenCode edits reach the guard, refusals fail closed, VibeItOut in OpenCode |
| 0.10.10 | 2026-12-21 | `VAULT.1` | As built (#41): capture refuses missing keywords and project-id keywords, project from link targets, tags that are inventory ids are projects (R-VAULT-016.C7-C8, R-VAULT-022.C11, R-VAULT-005.C8) |
| 0.10.9 | 2026-12-21 | `VAULT.1` | As built (#40): followed projects, unregistered project ids in doctor, keyword-is-project warning, project handoff daily logs, brief keeps scope and warning |
| 0.10.8 | 2026-12-21 | `VAULT.1` | As built (#38): weak_match beside an all-terms match (R-VAULT-014.C4), baseline calibration of the weak-match level (C12), policies name sio-vault vectors status (R-VAULT-002.C13) |
| 0.10.7 | 2026-12-21 | `VAULT.1` | As built (#37): latest-result near-tie break by updated date (R-VAULT-010.C7); embedded text without figures and symbols, formula-dense chunks with heading and summary, hash over embedded text (R-VAULT-013.C12-C14) |
| 0.10.6 | 2026-12-21 | `VAULT.1` | As built (#36): R-VAULT-007 full-text ranking — titles first, whole-token short names and numbers |
| 0.10.5 | 2026-12-21 | `VAULT.1` | As built (#35): hybrid fusion guard beside an all-terms match (R-VAULT-014.C10, C11) |
| 0.10.4 | 2026-12-21 | `ARCH.VAULT`, `VAULT.1` | As built (#34): baseline set and replay harness, compare actors left out of curation, project scope in feedback recent/stats |
| 0.10.3 | 2026-12-20 | `VIBE.1` | as built (#31): R-VIBE-025 C5, health with an unreadable design tier |
| 0.10.2 | 2026-12-20 | `LIFE.1` | as built (#30): R-LIFE-029 pack refusals and hint |
| 0.10.1 | 2026-12-20 | `ISSUE.1` | as built (#29): the design gate's exemptions for the runner, batch refusal wording (R-ISSUE-032) |
| 0.10.0 | 2026-12-20 | `VAULT.1` | Vault retrieval queue (#34–#43): compare actors, baseline replay, fusion, full-text ranking, embedded text, weak signal, capture checks, project scope, capture metadata, backfill, read-only ledger |
| 0.9.3 | 2026-12-20 | `DOCS.1` | as built (#28): inline markdown_extensions are left as written (R-DOCS-032.C7) |
| 0.9.2 | 2026-12-20 | `DOCS.1` | R-DOCS-031 as built (#27): the refusals of mockups exempt |
| 0.9.1 | 2026-12-20 | `DOCS.1` | as built (#26): R-DOCS-030 mockup check; coverage count wording |
| 0.9.0 | 2026-12-19 | `DOCS.1`, `LIFE.1` | corrected decision 4 on #6: mockitdown from PyPI, pinned to the minor version |
| 0.8.0 | 2026-12-19 | `DOCS.1`, `ISSUE.1`, `LIFE.1`, `VIBE.1` | mockup or exemption per screen: check, mockups command, mockitdown in sites, ready and queue gate, init pack, health, design steps (#6) |
| 0.7.3 | 2026-12-16 | `ARCH.ISSUE`, `ARCH.LIFE`, `ARCH.VAULT` | as built (#25): the facades re-export public names and the private names callers reach (A-ISSUE-2, A-VAULT-3, A-LIFE-1) |
| 0.7.2 | 2026-12-16 | `ARCH.PLUG` | as built (#24): build steps share skill and agent generation (A-PLUG-1, A-PLUG-2) |
| 0.7.1 | 2026-12-16 | `ARCH.DOCS`, `ARCH.VAULT`, `DOCS.1` | Specification audit (#23): module names after the splits corrected in A-VAULT-3, A-DOCS-1 and R-DOCS-001; suspects settled |
| 0.7.0 | 2026-12-15 | `VIBE.1` | import lines are not duplicated code (#21) |
| 0.6.1 | 2026-12-15 | `ARCH.VAULT` | as built (#22): the evaluation scripts' shared helper is listed under A-VAULT-6 |
| 0.6.0 | 2026-12-15 | `VIBE.1` | dup_exclude leaves copies kept on purpose out of the duplicate count (#21) |
| 0.5.9 | 2026-12-14 | `ARCH.VAULT` | A-VAULT-3 as built: where the hybrid label is built (#20) |
| 0.5.8 | 2026-12-14 | `ARCH.PLUG` | A-PLUG-1, A-PLUG-2 as built: shared build_common helper (#18) |
| 0.5.7 | 2026-12-14 | `ARCH.VAULT` | as built (#17): query engine split into modules behind the query.py façade (A-VAULT-3) |
| 0.5.6 | 2026-12-14 | `ARCH.ISSUE` | refactor (#16): api.py split into _ctx, issue_write, queue_api and notes |
| 0.5.5 | 2026-12-14 | `ARCH.LIFE` | as built (#19): lifecycle_common.py holds the shared helpers |
| 0.5.4 | 2026-12-14 | `ARCH.LIFE` | as built (#15): lifecycle.py split into lifecycle_init, lifecycle_change and lifecycle_sources |
| 0.5.3 | 2026-12-14 | `ARCH.DOCS` | As built (#14): A-DOCS-1..4 name the modules the documents tool is split into |
| 0.5.2 | 2026-12-14 | `ARCH.VIBE` | As built (#13): A-VIBE-1 names the split command modules |
| 0.5.1 | 2026-12-14 | `LIFE.1`, `PLUG.1`, `VAULT.1`, `VIBE.1` | audit (#12): clauses and test cases as built |
| 0.5.0 | 2026-12-14 | `ISSUE.1`, `LIFE.1`, `PLUG.1`, `VAULT.1`, `VIBE.1` | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21) |
| 0.4.1 | 2026-12-14 | `VAULT.1` | Vault agents declare effort (#3) |
| 0.4.0 | 2026-12-14 | `PLUG.1` | Cost recorder: caller detection (R-PLUG-022) |
| 0.3.1 | 2026-12-14 | `PLUG.1` | Cost recorder as built: session ID preferred; TC-2 automated (#2) |
| 0.3.0 | 2026-12-14 | `ARCH.PLUG`, `LIFE.1`, `PLUG.1`, `VIBE.1` | Model delegation and cost ledger (SRC-19); commit path selection (SRC-20) |
| 0.2.0 | 2026-11-29 | `ARCH.DOCS`, `ARCH.ISSUE`, `ARCH.LIFE`, `ARCH.PLUG`, `ARCH.REF`, `ARCH.VAULT`, `ARCH.VIBE`, `DOCS.1`, `ISSUE.1`, `LIFE.1`, `PLUG.1`, `REF.1`, `VAULT.1`, `VIBE.1` | First content: requirements with test cases, architecture elements, stored entities and decisions for every area, reverse-engineered from the code and migrated from the earlier specification where still accurate |
| 0.1.0 | 2026-01-01 | `index.md`, `meta/change-history.md` | Initialized. |

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.1.0 | 2026-01-01 | Page created |
