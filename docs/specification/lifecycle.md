---
title: "SpecItOut lifecycle and workflows"
spec_version: 0.10.2
status: draft
updated: 2026-12-20
page_id: LIFE.1
---

# SpecItOut lifecycle and workflows

The lifecycle commands of the SpecItOut plugin, as built. Each `sio` subcommand named in a clause is a component
of the element that provides it: `sio env`, `init`, `context`, `change`, `handoff`, `reconcile` and `source` of the
lifecycle CLI (A-LIFE-1); `sio templates` of the template engine (A-LIFE-2); `sio items`, `correct`, `release`,
`coverage`, `plan` and `config` of the stage steps (A-LIFE-3); `sio proto` of the prototype reader (A-LIFE-4); the
skills and agents of A-LIFE-5; `bin/sio`, `route.sh`, `check_setup.sh` and the host files of A-LIFE-6; and
`publish_pages.sh` of A-LIFE-7. The implementation profiles (`impl-*`) and the lifecycle policies are covered as
one requirement each (R-LIFE-007, R-LIFE-028).

Every command prints JSON (except `sio context`) and refuses with a message rather than guessing. Requirements
that carry over the earlier specification (SRC-17) say so in their prose.

### R-LIFE-029 — A new design tier names its mockup pack

**Requires:** R-LIFE-002, R-VIBE-003, R-DOCS-032

The pack belongs to the design tier's configuration, not the manifest (decision 3 on issue #6), so the tier
carries it wherever it lives, including a design repository shared by several products. `base` is
mockitdown's own default pack, neutral between platforms; a project picks a framework pack (`swiftui`,
`fluent`, `material`, …) at init or later with `vio-docs mockups pack`. A new tier has no screens, so naming
a pack at init never fails a check.

The hosted Pages build installs the site's `requirements.txt`, which names mockitdown from PyPI
(`mockitdown[markdown]>=0.5,<0.6`, R-DOCS-032), so the workflow needs no source variable (SRC-25 corrected the first decision, which had one).

---

### R-LIFE-030 — SpecItOut design steps and shared policies: a mockup per screen

**Requires:** R-LIFE-028, R-DOCS-031, R-DOCS-032

SpecItOut projects with a design tier use the same library, the same check and the same issue client as
VibeItOut prototypes, and had the same gap: `ux-designer` drew "a mockup when one helps", `ux-reviewer` did
not look for a missing one, and `design-format` documented only the mockup's format (issue #6). The
policies are shared, so this requirement changes them for both plugins; the steps are SpecItOut's own.

`design-format` also told readers to `pip install mockitdown`, which was thought to fail. The package is on PyPI (SRC-25); the policy now says what `requirements.txt` names, and never that the package is unavailable.

---

### R-LIFE-001 — Layouts and tier placement

A layout decides only where each tier lives; every layout runs the same process. `consolidated` is the default
choice for one product; `standalone` suits a product too small for separate document repositories.

Migrated from R-INIT-014 of the earlier specification (SRC-17): "every repository's manifest names exactly the
kinds it holds" still holds; branch-per-kind layouts and domain projects no longer exist.

---

### R-LIFE-002 — Design tier and shared design repository

**Requires:** R-LIFE-001

A product without a UI has no design tier. Several products may share one design repository (a media suite):
each product's definition becomes one of its upstreams and the design cites features qualified by product name.

---

### R-LIFE-003 — Init dry run, apply and the files it writes

**Requires:** R-LIFE-001, R-LIFE-014

Nothing irreversible happens without `--apply`. The manifest is the single place the clients read paths from.

Migrated from R-INIT-003, R-INIT-004, R-INIT-008 and R-INIT-013 of the earlier specification (SRC-17): the
manifest's name, kind and `specVersion: null` hold; init now refuses only a clashing manifest, and keeps other
existing files. The initial `requirement` issue, the checker script and the vault note of the earlier
initialization are not built.

---

### R-LIFE-004 — Template catalogue and matching

The ranking encodes the developer's defaults: Python for utilities, native before Electron, a Node server only as
a prototype (`preference: -5`).

---

### R-LIFE-005 — Template rendering

Templates are plain files with placeholders, so a new one needs no code.

---

### R-LIFE-006 — Implementation bootstrap at init

**Requires:** R-LIFE-004, R-LIFE-005, R-LIFE-003

The platform's own scaffolder (`dotnet new`, `cargo`, `npm`) knows its toolchain best; the template adds what
SpecItOut needs on top (ADR-LIFE-2).

Migrated from R-INIT-009 of the earlier specification (SRC-17): the implementation site on the `docs` branch,
never on the main branch, holds.

---

### R-LIFE-007 — Implementation policy profiles

One requirement covers the whole family of implementation profiles (`shared/policies/impl-*.md`); each file is a
policy text served by `sio-policy`, and the guard asks for a project's profiles before its first source edit.

Migrated from F-LIFE-4 C2 and C4 of the earlier definition (SRC-18).

---

### R-LIFE-008 — Project discovery and sio env

`sio env` is the one place an agent learns where the tiers are; every other command uses the same lookup.

---

### R-LIFE-009 — Issue context bundle

**Requires:** R-LIFE-008

An agent addressed by an issue loads its whole bundle with one call (agent contract: addressed by ID, loads its
own bundle).

---

### R-LIFE-010 — Change start and record

**Requires:** R-LIFE-008

The policy `change-control` lists these steps; the commands make them identical for every author agent.

Migrated from F-FLOW-2 C2 and C8 of the earlier definition (SRC-18): a change's working files exist only while
it is proposed, on a branch of their own.

---

### R-LIFE-011 — Change validate and outside drafts

Drafts written by MockItOut or ArchItOut arrive as `.draft/` folders; they are adopted under an issue and then
reviewed and recorded like any other.

Migrated from F-FLOW-2 C9 (validate as if applied) and F-DSGN-1 C6 (design-tool edits arrive as drafts) of the
earlier definition (SRC-18).

---

### R-LIFE-012 — Change apply

**Requires:** R-LIFE-010, R-LIFE-011

One approved change set is one release. The approval is a person's label unless the review preset makes the
gate automatic.

Migrated from F-FLOW-2 C11 and C12 and F-PIPE-2 C6 of the earlier definition (SRC-18): apply releases, tags,
deletes the branch and closes the issue; binding the approval to a commit hash was not built.

---

### R-LIFE-013 — Handoff and reconcile

Push is the primary path: the end of one stage files the next stage's intake, stamped with the version.
Reconciliation is the script-only safety check that costs no agent tokens.

Migrated from F-FLOW-1 C1, C2 and C4 and F-PIPE-3 C1 of the earlier definition (SRC-18).

---

### R-LIFE-014 — Source records and ingest batches

A source quotes its document verbatim, so a later question about what a stakeholder asked is answered from the
record.

Migrated from F-ING-1 C3 and C5 of the earlier definition (SRC-18): one batch `ING-n` with one source per
document holds; a source is a file `SRC-n.md`, not a folder.

---

### R-LIFE-015 — Document text extraction and assets

**Requires:** R-LIFE-014

Extraction uses the standard library only (`zipfile` and regular expressions), so no document library is a
dependency.

Migrated from F-ING-1 C2 of the earlier definition (SRC-18): the formats hold, with XLSX, HTML, SVG and iWork
added.

---

### R-LIFE-016 — Verification and acceptance items

Manual checks are structured data, never body text, so a release can count them.

Migrated from F-PIPE-9 of the earlier definition (SRC-18): items with steps and expected results, a failure
filing a bug, and a person deciding hold; the separate `verification` issue type and the app's manual-testing
mode were not built.

---

### R-LIFE-017 — Corrections in the layer at fault

A bug whose cause is above the code waits only for the correction's approval, not its release; it is verified
after the correction is applied.

Migrated from F-PIPE-6 of the earlier definition (SRC-18).

---

### R-LIFE-018 — Release readiness and release record

The go/no-go is the Product Owner's; the record is permanent.

Migrated from F-LIFE-1 of the earlier definition (SRC-18): the candidate, the readiness report, the human-only go
and the record on the implementation site hold; distribution per profile and generated retrospectives were not
built.

---

### R-LIFE-019 — Specification coverage

Coverage counts clauses against the `verifies:` lists of test cases, the same rule the spec format sets.

---

### R-LIFE-020 — Queue plan in waves

The plan is computed from dependencies and priority; nothing is stored.

---

### R-LIFE-021 — Global configuration

The global configuration holds delegation, pricing and the vault path; changing it is always shown first.

---

### R-LIFE-022 — Graduated prototype status

The production project knows its prototype only through the reference VibeItOut's graduation wrote.

---

### R-LIFE-023 — Prototype evidence and coverage

**Requires:** R-LIFE-022

Reading at the tags means a prototype edited after its freeze cannot change the evidence (ADR-LIFE-3).

Migrated from F-LIFE-3 AC2 of the earlier definition (SRC-18): every production item cites the prototype item it
came from, or is marked new.

---

### R-LIFE-024 — Skills and agents

Skills are short: rules live in policies and shared actions in scripts, so a skill says which policies, which
commands and what to hand back. The generator is `SpecItOut/scripts/build_plugin.py`.

Migrated from F-PIPE-1 C2 of the earlier definition (SRC-18): shared blocks inserted at build time. The research
spike agent (`researcher`) and skill (`sdd-research`) remain; the spike issue type is the issue client's.

---

### R-LIFE-025 — Host files and setup check

Claude Code loads the plugin as one unit; the other hosts read its parts from separate places, so the host files
say what each needs.

---

### R-LIFE-026 — Command routing by project kind

One wrapper per command serves both plugins, so a stale entry on the PATH cannot pick the wrong one
(ADR-LIFE-4).

---

### R-LIFE-027 — Publishing the documentation site

Built HTML goes to the pages branch, never to a source branch; the working tree is untouched.

Migrated from R-INIT-015 of the earlier specification (SRC-17): the branch names `gh-pages` and `pages` hold; the
branch is created on first publish rather than at init.

---

### R-LIFE-028 — Lifecycle policies

The policies are the rules agents load with `sio-policy need`; the commands of this area carry them out. Their
text is in `shared/policies/`.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.10.2 | 2026-12-20 | as built (#30): --mockup-pack is also refused with --design-repo; the hint is printed before either missing-tool failure |
| 0.9.0 | 2026-12-19 | corrected decision 4 (#6): mockitdown from PyPI, line mockitdown[markdown]>=0.5,<0.6, no MOCKITDOWN_SOURCE |
| 0.5.1 | 2026-12-14 | audit (#12): clauses and test cases as built; audit (#12): test cases name the tests that verify them |
| 0.5.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21); Topics cost and forge (SRC-21) |
| 0.3.0 | 2026-12-14 | Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19) |
| 0.2.0 | 2026-11-29 | Page created |
| 0.9.0 | 2026-12-19 | corrected decision 4 (#6): mockitdown from PyPI, line mockitdown[markdown]>=0.5,<0.6, no MOCKITDOWN_SOURCE |
| 0.5.1 | 2026-12-14 | audit (#12): clauses and test cases as built; audit (#12): test cases name the tests that verify them |
| 0.5.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21); Topics cost and forge (SRC-21) |
| 0.3.0 | 2026-12-14 | Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19) |
| 0.2.0 | 2026-11-29 | Page created |
