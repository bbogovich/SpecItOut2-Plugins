# Graduation

A prototype shows what the product is; graduation turns its outputs (code, draft definition, draft design
when it has a UI, draft specification, implementation site) into SpecItOut repositories for a production rebuild from scratch.

## The decision

Graduation is the developer's decision, never triggered automatically. Record it in the prototype's
definition: `sio source add --title "Graduation decision" --text "<the developer's words>"`.

## Readiness — `sio graduate --check`

It runs every condition a tool can decide: both worktrees clean; `sio-docs check` passes; no suspect
citations; no open drafts; every feature has acceptance criteria; with a design tier, design coverage (every feature served, every
screen reached, every use case complete); every requirement has a test case; the
implementation site has module pages; nothing pending in the ledger; no open clarification questions;
health not red; tests pass (`--run-tests`). What a tool cannot decide (every requirement the prototype
meets is defined; every module explained) is the auditors' work: run `vibe-audit` first. The developer
fixes each failing point or accepts it as a known gap; a known gap becomes an open question in the new
definition.

## Freeze

`sio run stop`, then `sio graduate --freeze --apply`. It tags `proto-v<definition version>` on `main` and
`proto-v<definition version>-docs` on `docs` (a tag names one commit), and marks the prototype frozen: no
play, no commit, no edits. It stays runnable at its tag for side-by-side comparison.

## Initialize — `sio graduate --to`

`sio graduate --to DIR --name N --layout federated|consolidated|standalone --apply` runs SpecItOut's init, enables
the `specitout` plugin in each new repository, records the prototype as reference `Proto` (repository,
tags, versions) in each manifest, and writes SRC-1 to SRC-3 for its definition, specification and
implementation, and SRC-4 for its design when it has one. Everything after this happens in the new
SpecItOut project, with approvals restored.

## Analysis, not migration

The prototype's documents are evidence of what the product must do and of what went wrong building it,
not a design to copy. The analysis reads all of them, with their history:
- **Instability**: items with many change records or as-built corrections — design these deliberately.
- **Defects**: bug issues per requirement. **Debt**: refactor history and the last health report.
- **Absences**: security, scale, accessibility, localisation, observability, upgrade paths.
- **Use**: the design's use cases, flows and screens as the prototype was actually used, with its
  as-built screenshots; the production design is drawn again in SpecItOut's design stage from them.
- **Growth**: features the developer deferred.
Production architecture comes first (an ADR wherever it departs from the prototype), then features and
requirements, each approved.

## Trace and oracle

Each production feature and requirement cites its origin in `source`, qualified and pinned
(`Proto:F-12@0.9.0`, `Proto:SCR-GEN-02@0.4.0`, `Proto:R-SYNC-004@1.3.0`), or is marked new. Prototype test cases for kept behaviour
become characterization tests: the rebuild passes them, or an ADR says why the behaviour changed.
Promoting the prototype's code in place is allowed only as a recorded decision after a code-quality review.
