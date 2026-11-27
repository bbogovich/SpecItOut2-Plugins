# Graduation

A prototype shows what the product is; graduation turns its outputs (code, draft definition, draft design
when it has a UI, draft specification, implementation site) into SpecItOut repositories for a production rebuild from scratch.

## The decision

Graduation is the developer's decision, never triggered automatically. Record it in the prototype's
definition: `vio source add --title "Graduation decision" --text "<the developer's words>"`.

## Readiness — `vio graduate --check`

It runs every condition a tool can decide: both worktrees clean; `vio-docs check` passes; no suspect
citations; no open drafts; every feature has acceptance criteria; with a design tier, design coverage (every feature served, every
screen reached, every use case complete); every requirement has a test case; the
implementation site has module pages; nothing pending in the ledger; no open clarification questions;
health not red; tests pass (`--run-tests`). What a tool cannot decide (every requirement the prototype
meets is defined; every module explained) is the auditors' work: run `vibe-audit` first. The developer
fixes each failing point or accepts it as a known gap; a known gap becomes an open question in the new
definition.

## Freeze

`vio run stop`, then `vio graduate --freeze --apply`. It tags `proto-v<definition version>` on `main` and
`proto-v<definition version>-docs` on `docs` (a tag names one commit), and marks the prototype frozen: no
play, no commit, no edits. It stays runnable at its tag for side-by-side comparison.

## Initialize — `vio graduate --to`

`vio graduate --to DIR --name N --layout federated|consolidated|standalone --apply` runs SpecItOut's init, enables
the `specitout` plugin in each new repository, records the prototype as reference `Proto` (repository,
tags, versions) in each manifest, and writes SRC-1 to SRC-3 for its definition, specification and
implementation, and SRC-4 for its design when it has one, and sets the `fast-track` review preset. Everything
after this happens in the new SpecItOut project, with approvals restored.

## After graduation

The analysis happens in the new SpecItOut project, under its `adoption` policy and `sdd-adopt-prototype`
skill: the prototype's documents are evidence, not a design to copy. Freeze records what that analysis
reads: the issues branch (tag `proto-v<def>-issues`), a health snapshot and the known gaps
(`--freeze --known-gap "<point>" …`). The production items cite their origin as `Proto:ID@version`.
