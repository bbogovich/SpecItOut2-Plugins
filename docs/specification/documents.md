---
title: "Documents tool (sio-docs)"
spec_version: 0.9.3
status: draft
updated: 2026-12-20
page_id: DOCS.1
---

# Documents tool (sio-docs)

Requirements of the documents tool, `shared/lib/sio_docs.py` with `shared/lib/sio_pages.py` (launched as
`sio-docs` or `vio-docs`, A-DOCS-1 to A-DOCS-5), and of the `sio spec` and `sio docs page` clients (A-DOCS-6,
A-DOCS-7). The subjects of the clauses are these elements and their commands: *the item engine* (A-DOCS-2),
*the tier graph* (A-DOCS-4), *the page-plan site* and *the page-plan check* (A-DOCS-5), and the commands by name
(`new`, `record`, `release`, `build`, `check`, …).

The requirements follow the work: the item format (R-DOCS-001 to R-DOCS-004), changes and releases (R-DOCS-005
to R-DOCS-010), the site and its check (R-DOCS-011 to R-DOCS-015), reading (R-DOCS-016, R-DOCS-017), suspects
(R-DOCS-018 to R-DOCS-020), renames (R-DOCS-021, R-DOCS-022), the design tier (R-DOCS-023, R-DOCS-024), the
ledger (R-DOCS-025, R-DOCS-026), the clients (R-DOCS-027, R-DOCS-028) and the tier templates (R-DOCS-029).
All were written from the code as built.

### R-DOCS-001 — Item identity and front matter

The front matter is a deliberate subset of YAML (ADR-DOCS-1): flat keys, one-line lists, nothing nested. The
tool writes `refs`, `pins`, `hash` and the other tool keys; an author writes the rest.

---

### R-DOCS-002 — Clause syntax

Labels are permanent: a deleted label is never reused, so `R-DOCS-002.C3` always means the same clause. A label
with a letter suffix (`S3a`) does not match C1; such a line is read as a note clause by this module.

---

### R-DOCS-003 — Tracked files and the content hash

The hash is what change records chain on (R-DOCS-006) and what `check` compares (R-DOCS-014). Images are
versioned by hash only: a change record names the new hash, not the bytes.

---

### R-DOCS-004 — Creating an item

`new` is the only way an item is created; afterwards an unreleased item is edited directly, and a released one
only through a draft (R-DOCS-005).

---

### R-DOCS-005 — Drafting and recording a change

Change control and the VibeItOut flow call these commands; a person never writes `base.md` or a record by hand.

---

### R-DOCS-006 — Change record format

**Requires:** R-DOCS-003

Keyed by label and checked by hash (ADR-DOCS-2), a record says which obligations changed and cannot be applied
to the wrong state. The word diff costs a fraction of a full replace while staying lossless.

---

### R-DOCS-007 — Replaying history

**Requires:** R-DOCS-006

A record written against another state is refused rather than silently misapplied; `check` reports the failure
(R-DOCS-014.C3).

---

### R-DOCS-008 — Releasing a tier

**Requires:** R-DOCS-005

A release stamps every pending item of the tier, whoever created it; in a worktree shared by several sessions,
release what is ready together. C5 is the fix of issue #3 (ADR-DOCS-3).

---

### R-DOCS-009 — Choosing the tiers to release

A release never guesses between tiers.

---

### R-DOCS-010 — Collapsing a pre-release history

**Requires:** R-DOCS-007

Only for items released by a tool from before issue #3; never delete records by hand.

---

### R-DOCS-011 — Rendering narrative pages

Requirements render prose only (their clauses stay in Tier A for agents); architecture, model and decision
items render their clause tables.

---

### R-DOCS-012 — Generated history, diagrams and builds at a version

Revision rows for narrative edits are written by hand; rows for item changes are generated, so a page's history
is never forgotten.

---

### R-DOCS-013 — Site configuration and requirements.txt

`requirements.txt` is curated by hand after it is first written (policy docs-sites); Zensical runs only the
plugins it replaces (ADR-DOCS-5).

---

### R-DOCS-014 — Check: item integrity

These are the failures that mean the history no longer explains the files.

---

### R-DOCS-015 — Check: placement, citations, prerequisites and the site

The citation rules let a specification cite the definition by bare ID (`source: [F-DOCS-1]`) through
`external_prefixes` when the definition is not configured as an upstream tier.

---

### R-DOCS-016 — Reading items: show, lens, changes, map

These commands are how an agent reads a tier; the site is for people.

---

### R-DOCS-017 — Locating and ordering items

`locate` is a starting point for a person or an agent mapping a loose report onto items, never a decision.

---

### R-DOCS-018 — Upstream tiers and pins

A pin is what the item was written against; nothing is copied from another repository.

---

### R-DOCS-019 — Suspect citations

**Requires:** R-DOCS-018

Suspects are information: in a prototype they never block an issue; the audit settles them.

---

### R-DOCS-020 — Repinning

**Requires:** R-DOCS-019

Pins are tool keys, so a repin raises no suspect downstream; the reason for it goes on the issue.

---

### R-DOCS-021 — Renaming an item

Text mentions are often examples of the ID format rather than citations, so they are listed for a person to
judge.

---

### R-DOCS-022 — Promoting a scoped item

Scoped items live in the folder of the item they serve (policy spec-format); promotion moves one out when a
second item needs it.

---

### R-DOCS-023 — Design tier: page plans and templates

The design tier's formats are in policy design-format; this requirement covers how the site is assembled.

---

### R-DOCS-024 — Design tier: checks and coverage

**Requires:** R-DOCS-023

Coverage warnings are information; they never fail a build or a check.

---

### R-DOCS-025 — Ledger record

In a VibeItOut prototype the ledger is `implementation/ledger/`, beside the implementation site's narrative.

---

### R-DOCS-026 — Ledger status, diff and page

**Requires:** R-DOCS-025

Pending work is computed, never stored (ADR-DOCS-4).

---

### R-DOCS-027 — Specification client (sio spec)

Reads the compiled site, never Tier A, so it works for any specification published in this format.
Migrated from R-WS-007 (V5–V8, the `references` key) of the earlier specification (SRC-17).

---

### R-DOCS-028 — Docs-page client (sio docs page)

An implementation site lives on its `docs` branch; an agent resolving an anchor there reads exactly one section.
Migrated from R-DOC-012 (C2) of the earlier specification (SRC-17).

---

### R-DOCS-029 — Tier configuration templates

Initialization (SpecItOut's `sio init`, VibeItOut's `vio init`) copies these and adjusts them to the layout; the
render templates stay in the plugin unless a project overrides one.

---

### R-DOCS-030 — Design tier: a mockup or an exemption per screen

**Requires:** R-DOCS-024

A screen nobody has drawn used to pass every check (issue #6): `check_mockup` in `sio_pages.py` validated a
mockup's tags and callouts when there was one, and said nothing when there was none. The developer decided that
every screen and dialog has a mockup or a one-line exemption, and that a screen with neither is a check error.

What counts as a mockup is what the site shows as one, so the check and `{{mockup}}` can never disagree. A
mockitdown block pasted into the prose is not a mockup: it carries no `.id` tags the check can compare with
the `E` clauses. The exemption follows the form features already use for a design they do not need,
`design: none — <reason>`.

The error applies only once the tier names its pack (R-DOCS-031 names it). Until then the same finding is a
coverage warning, so design tiers made before this change keep building; naming the pack is the migration
step, and `vio-docs mockups pack` refuses it while screens still lack both.

---

### R-DOCS-031 — Design tier: the mockups command

**Requires:** R-DOCS-030

The migration path for a design tier made before mockups were required (issue #6). HackCAD has 131 screens
and dialogs and no mockup: hand-editing 131 items is not a migration. The developer (or `design-auditor`) runs

    vio-docs mockups exempt --missing --reason "designed before mockups were required; the design audit backfills it" --issue <n>
    vio-docs release --bump patch --tier design --summary "mockup exemptions"
    vio-docs mockups pack swiftui

and the design tier is gated from then on. Each exemption is an honest record that the screen has no picture
yet, and `design-auditor` replaces exemptions with real mockups at each audit (R-VIBE-026). An exemption is
`editorial` and released as a patch: it changes nothing the product must do.

`mockups pack` refuses while screens are missing, because naming the pack turns each of them into a check
error, and `vio commit` refuses a failing check.

---

### R-DOCS-032 — Sites with a design tier render mockitdown

**Requires:** R-DOCS-013, R-DOCS-030

The site could not render a mockup at all: neither the definition `site.yml` template nor the generated
`requirements.txt` knew mockitdown (issue #6). The extension is added when `mkdocs.yml` is generated rather
than written into `site.yml` templates, so existing sites gain it at their next build and its pack follows
the design tier's configuration (one place, R-DOCS-030.C1). A site that configures mockitdown itself keeps
its own settings.

mockitdown is the developer's MIT project and is on PyPI (0.1.0 to 0.5.0 when checked), so the site names it like any
package, pinned to the minor version: `mockitdown[markdown]>=0.5,<0.6`. The first decision on issue #6 assumed it was not on PyPI and used a
source variable and the developer's checkout; the developer corrected that (SRC-25). The line holds no machine path.

`requirements.txt` is never overwritten once written, so an existing site is told what line to add.

The extension and fence are added by editing the site file's lines, so comments and every other setting stay as written. A file whose extensions are written as an inline list is not edited (C7): the developer adds the two entries.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.9.3 | 2026-12-20 | as built (#28): inline markdown_extensions are left as written and coverage says to add the extension and fence by hand (C7) |
| 0.9.2 | 2026-12-20 | as built (#27): exempt refuses retired screens, existing exemptions, invalid mockup values and open drafts that already have a mockup, and --missing with nothing to exempt changes nothing; an open draft is recorded, a never-released screen edited in place |
| 0.9.1 | 2026-12-20 | as built (#26): coverage count leaves out the maturity and mockups lines; a mockups object without a pack names none |
| 0.9.0 | 2026-12-19 | corrected decision 4 (#6): mockitdown from PyPI, line mockitdown[markdown]>=0.5,<0.6, no MOCKITDOWN_SOURCE |
| 0.7.1 | 2026-12-16 | as audited (#23): names the module that holds each function after the splits (node_detail in query_context.py; dump_fm in sio_items.py; sio_docs.py an entry point over sibling modules) |
| 0.2.0 | 2026-11-29 | Page created |
| 0.9.2 | 2026-12-20 | as built (#27): exempt refuses retired screens, existing exemptions, invalid mockup values and open drafts that already have a mockup, and --missing with nothing to exempt changes nothing; an open draft is recorded, a never-released screen edited in place |
| 0.9.1 | 2026-12-20 | as built (#26): coverage count leaves out the maturity and mockups lines; a mockups object without a pack names none |
| 0.9.0 | 2026-12-19 | corrected decision 4 (#6): mockitdown from PyPI, line mockitdown[markdown]>=0.5,<0.6, no MOCKITDOWN_SOURCE |
| 0.7.1 | 2026-12-16 | as audited (#23): names the module that holds each function after the splits (node_detail in query_context.py; dump_fm in sio_items.py; sio_docs.py an entry point over sibling modules) |
| 0.2.0 | 2026-11-29 | Page created |
