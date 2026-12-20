---
title: "Features: Documents tool (sio-docs)"
def_version: 0.8.0
status: draft
updated: 2026-12-19
page_id: FEAT.DOCS
---

# Features: Documents tool (sio-docs)

The documents tool (`sio-docs` in SpecItOut, `vio-docs` in VibeItOut) keeps a project's definition, design and
specification as **items**: one folder per feature, requirement, element, entity, decision or design object, with
numbered clauses an agent reads and a `prose.md` people read. Every change to a released item is a recorded,
replayable change record; a release gives the tier its next version; the site is compiled from the items and
checked against them. Around that core sit the reading commands (`show`, `changes`, `locate`, `order`), suspect
tracking across tiers, the design tier built from page plans, the implementation ledger, and the `sio spec` and
`sio docs page` clients that read published sites.

The features were written after the code (`reverse_engineered`); several carry forward features of the earlier
definition of the format (SRC-18).

### F-DOCS-1 — Documents kept as items with numbered clauses

**Problem.** A specification kept as prose pages is expensive to read for an agent that needs one obligation,
and two versions of a page can only be compared as text.

**Change.** Every feature, requirement, architecture element, entity, decision and design object is an item: a
folder with a small clause file an agent reads, a `prose.md` for people, and its test cases or mockups beside
them. The compiled site (F-DOCS-4) is generated from these items.

Migrated from F-FMT-1 (C1, C3) and F-REPO-4 (C3) of the earlier definition (SRC-18).

### F-DOCS-2 — Every change recorded and replayable

**Requires:** F-DOCS-1

**Problem.** Without a record per change, nobody can say which obligations changed between two versions,
and an implementation cannot tell what it still has to apply.

**Change.** Changes go through a draft and become numbered change records stating clause operations by label,
verified against content hashes, so the item's history replays exactly.

Migrated from F-FMT-1 (C3, C4) of the earlier definition (SRC-18).

### F-DOCS-3 — Versioned tier releases

**Requires:** F-DOCS-2

**Problem.** A change record without a version cannot be placed in the history, and a reader cannot ask what
changed between two releases.

**Change.** A release bumps the tier's version once per change set and stamps every pending record with it; a new
item starts its history at its first release.

Migrated from F-FMT-1 (C5) of the earlier definition (SRC-18).

### F-DOCS-4 — A documentation site compiled from the items

**Problem.** Pages written by hand drift from the items they describe, and a reader cannot see a page as it was
at an earlier release.

**Change.** The site is compiled: narrative pages hold prose and slot markers, the build places the items, adds
the revision rows and diagrams, and writes `mkdocs.yml` for Zensical (or MkDocs).

Migrated from F-FMT-1 (C2) and F-DOCS-1 (C5, C9, C10) of the earlier definition (SRC-18). Its page types, generated navigation and page budgets are not built and were dropped.

### F-DOCS-5 — An integrity check on every tier

**Requires:** F-DOCS-2

**Problem.** A format that is only described drifts: items edited by hand, citations to IDs that do not
exist, pages missing from the navigation.

**Change.** One command checks every tier and is the floor every commit passes (`vio commit` and
`sio change validate` run it).

Migrated from F-FMT-1 (C4) and F-FMT-2 (C2, AC1) of the earlier definition (SRC-18).

### F-DOCS-6 — Reading only what a task needs

**Problem.** Catching up between two versions by reading pages costs far more than the changes themselves.

**Change.** Small read commands return one item, its neighbourhood, or the net clause changes between two
versions; prerequisites in `requires` give the order to build in.

Migrated from F-FMT-1 (C6, AC2) and F-FMT-2 (C1, C3) of the earlier definition (SRC-18). F-FMT-2.C4 (issue dependencies) belongs to the issue client.

### F-DOCS-7 — Suspect citations within and across tiers

**Requires:** F-DOCS-3

**Problem.** A change upstream (a feature) silently invalidates what cites it downstream (a use case, a
requirement).

**Change.** Pins record what each item was written against; `suspects` computes what to revisit, and `repin`
records a review that found nothing to change.

### F-DOCS-8 — Renaming and promoting items

**Problem.** Early items have bare IDs (`F-12`); giving them area codes by hand would break every citation.

**Change.** A rename is an editorial change record that keeps the old ID as an alias, so other tiers keep
resolving it while the tier itself is rewritten.

### F-DOCS-9 — A design tier built from an outline and page plans

**Problem.** Design items are many and varied; slots on fixed pages cannot arrange them by area with links
and generated indexes.

**Change.** The design tier is built from an outline and page plans with directives, through per-kind templates;
its own check validates relations, mockups and flows (policy design-format).

### F-DOCS-10 — The implementation ledger

**Requires:** F-DOCS-3

**Problem.** Without a record of the version implemented, the pending work of an implementation is unknown.

**Change.** One tool-written record per requirement; pending work is computed from the records and the
specification, never stored.

Migrated from F-FMT-3 of the earlier definition (SRC-18).

### F-DOCS-11 — Reading a specification or implementation site through the client

**Problem.** An agent that needs one requirement should not load the specification's pages, nor switch
branches to read an implementation page.

**Change.** The `sio` client returns exactly the part asked for, as JSON.

Migrated from R-WS-007 (the `references` key) and R-DOC-012 (C2) of the earlier specification (SRC-17).

### F-DOCS-12 — Every screen has a mockup or a stated exemption

**Requires:** F-DOCS-9

**Problem.** A design tier could release 131 screens and dialogs without a single mockup and queue 144 issues
from them, with `check` passing and coverage silent (SRC-24): the policies asked for "a mockup when one helps",
no skill step asked for one, `check` said nothing about a screen without one, and the site could not render
mockitdown at all. The gap was found only by reading the site.

**Change.** A mockup is now required, or a one-line reason why a screen has none. The design tier names the
mockitdown pack its mockups are drawn in; once it does, a screen with neither is a check error, and issues
citing it are not ready (F-ISSUE-10). A tier that names no pack keeps building with warnings: that is the
migration path for existing design tiers. A tier with many undrawn screens names its pack after one bulk
exemption, and the design audit then backfills real mockups and drops the exemptions as it goes.

mockitdown is on PyPI (0.1.0 to 0.5.0 when checked); the site installs it from there, pinned to the minor version
(`mockitdown[markdown]>=0.5,<0.6`), so no source variable or machine path is involved. SRC-24 first assumed it was not on PyPI; the
developer corrected that in SRC-25.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.8.0 | 2026-12-19 | corrected decision 4 (#6): mockitdown from PyPI, line mockitdown[markdown]>=0.5,<0.6, no MOCKITDOWN_SOURCE |
| 0.2.0 | 2026-11-29 | Page created |
| 0.2.0 | 2026-11-29 | Page created |
