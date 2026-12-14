---
title: "Features: SpecItOut lifecycle and workflows"
def_version: 0.4.0
status: draft
updated: 2026-12-14
page_id: FEAT.LIFE
---

# Features: SpecItOut lifecycle and workflows

What a developer, a Product Owner and the agents can do with SpecItOut's lifecycle commands (`sio`), its
skills and agents, from placing a new product's tiers (F-LIFE-1, F-LIFE-2) through change control and hand-offs
between tiers (F-LIFE-4, F-LIFE-5), source ingest (F-LIFE-6), the Test, Correct and Deliver steps (F-LIFE-7), and
reports (F-LIFE-8), to adopting a graduated prototype (F-LIFE-9), the plugin's skills, agents and hosts (F-LIFE-10)
and publishing a site (F-LIFE-11). The issue client (`sio issues`) and the documents tool (`sio-docs`) are
described in their own areas.

Several features carry over the earlier definition's lifecycle, ingest, pipeline and flow features (SRC-18) where
the plugins still implement them; each says which.

### F-LIFE-1 — Place a product's tiers with sio init

**Problem.** Each tier lives in a repository with its own manifest, site configuration and version file; assembling
them by hand is slow and easy to get wrong.

**Change.** `sio init` places every tier according to a named layout, shows the plan as a dry run, and on
`--apply` writes the manifests, the document skeletons and the site configuration, initializes git and builds
the sites. The `sdd-init` skill runs the interview first.

Migrated from F-LIFE-4 (initialization questions) of the earlier definition (SRC-18); the layout rules
replace R-INIT-014 of the earlier specification (SRC-17).

### F-LIFE-10 — Skills and agents for every stage, on three hosts

**Problem.** Skills that spelled out procedure drifted from the process, and commands on the PATH could reach
the wrong plugin.

**Change.** Skills and agents are generated from one source each; shared steps are scripts; the launchers route
by project kind.

Migrated from F-PIPE-1 C2 (shared blocks inserted at build time) and the agent roster of F-LIFE-2 of the earlier
definition (SRC-18); a skill's `process_version` was not built.

### F-LIFE-11 — Publish a documentation site

**Problem.** Publishing built HTML by hand put site output on source branches.

**Change.** `publish_pages.sh` builds with Zensical (or MkDocs) and force-pushes the result to the pages branch.

Migrated from R-INIT-015 of the earlier specification (SRC-17): the branch names hold, but the branch is created
at the first publish, not at init.

### F-LIFE-2 — Bootstrap an implementation from a template

**Problem.** Every new implementation repository reinvents its layout, build commands and conventions.

**Change.** A catalogue of bootstrap templates (`shared/templates/implementation/`) gives each kind and
platform a starting point, and the matching policy profiles (`impl-common`, `impl-library`, `impl-rust`, …) say
how such a project is built and managed.

Migrated from F-LIFE-4 and F-PIPE-10 of the earlier definition (SRC-18); the library's reference application is
now a policy rule (`impl-library`), not a build check. The docs-branch rule is migrated from R-INIT-009 of the
earlier specification (SRC-17).

### F-LIFE-3 — Read the project and an issue's context

**Problem.** Agents spent context discovering where tiers live and which version they read.

**Change.** Two read-only commands answer both questions in compact output.

### F-LIFE-4 — Change document items under change control

**Problem.** A change spread over page edits, version files and change-history rows was retyped by hand, so
what was approved and what landed could differ.

**Change.** Change control is scripted: drafts, records and the release are made by commands; a person's
`approved` label is the gate.

Migrated from F-FLOW-2 and F-PIPE-2 of the earlier definition (SRC-18): the working branch while proposed and
apply as one step still hold; change folders, `change.yaml` and approval bound to a commit hash were replaced by
`.draft/` folders and `CR-n.md` records. The adoption of design-tool drafts is migrated from F-DSGN-1 C6.

### F-LIFE-5 — Hand changes downstream and reconcile with upstream

**Problem.** Pulling every change since a pin mixed work items and detached work from the decision that caused it.

**Change.** Push is the primary path (handoff), and reconciliation is the safety check.

Migrated from F-FLOW-1 and F-PIPE-3 of the earlier definition (SRC-18): push handoffs with the parent version
and a scripted reconciliation hold; scheduled reconciliation is not built.

### F-LIFE-6 — Record and ingest source documents

**Problem.** Briefs and stakeholder documents arrived in many formats and left no trace in the definition.

**Change.** Each document becomes a quoted source record with its assets; the batch record is what
`ingest-analyst` works from.

Migrated from F-ING-1 of the earlier definition (SRC-18): one batch and one source per document hold; a source
is now one file `SRC-n.md` with an `assets/` folder rather than a folder per source.

### F-LIFE-7 — Verify, correct and deliver

**Problem.** Manual checks held issues open, spec-caused bugs passed the gate twice, and nothing recorded what a
release contained.

**Change.** Verification items, corrections and release records are structured data written by commands.

Migrated from F-LIFE-1, F-PIPE-6 and F-PIPE-9 of the earlier definition (SRC-18): the readiness report, the
PO-only go and the record on the implementation site hold; distribution per profile, retrospectives and the
app's manual-testing mode are not built.

### F-LIFE-8 — Coverage, queue plan and global configuration

**Problem.** Coverage, ordering and configuration were each assembled by hand.

**Change.** Three read-mostly commands report them as JSON.

### F-LIFE-9 — Read a graduated prototype

**Problem.** Adopting a prototype by copying its wording would carry its instability into production.

**Change.** The production project reads the prototype's evidence at its tags and tracks its own citations of it.

Migrated from F-LIFE-3 AC2 of the earlier definition (SRC-18); the rest of that feature is VibeItOut's.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.4.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21) |
| 0.2.0 | 2026-11-29 | Page created |
| 0.2.0 | 2026-11-29 | Page created |
