# Lifecycle

Nine stages. Agents draft at every stage and decide nothing; each stage has one human gate,
decided once per work item (a feature, a change request, or a correction issue).

| Stage | Owner | Produces | Gate |
|---|---|---|---|
| Initialize | Developer | Tiers placed; manifests, sites, queues (`sio init`) | Developer confirms the dry run |
| Define | Product Owner | Features `F-n`, change requests, use cases, personas | PO approves |
| Design | UX Designer | Design objects `UX-n`; the feasibility verdict marks architectural impact | Architect's verdict, then PO |
| Architect (optional) | Architect | `A-`, `M-`, `ADR-` items, global or scoped | Architect approves |
| Specify | Architect, Spec Maintainer | `R-` items with clauses and test cases | Architect approves, declares spec-ready |
| Implement | Developer, Architect | Issues per work item; tests first, code, docs | Batch accepted; each change reviewed |
| Test | QA, Developer, PO | Verification and acceptance items pass | Items pass; PO accepts |
| Correct | Developer | Diagnosis naming the layer at fault; fix; regression item | Developer approves each fix |
| Deliver | PO, Developer | Release record | PO's go / no-go |

**Activities inside stages** (not stages): ingest and spikes (Define), plan and decompose (start of
Implement), review (Implement), reconcile (whenever an upstream tier moved), capture (end of every run
and sitting), accept (Test).

**Entering Architect.** The feasibility verdict marks each feature change's impact: none (skip to
Specify), local (items scoped to the requirements it touches), global (global items and an ADR).
A technical change with no feature behind it enters through a specification issue of type
`architecture`, citing an ADR or a measurement; this is also the design-first lane.

**Layers at fault** (Correct): code, specification, architecture, design, definition. A cause above
the code is fixed by a correction change set in that layer before the code fix proceeds:
`sio correct file <bug> --layer <layer>` files it upstream (specification and architecture in the
specification project, design and definition in the definition project) and holds the bug at
`spec-gap`; `sio correct status --release` returns it to `diagnosed` once the correction is approved.
The fix is verified only after the correction is applied. The developer approves each fix.

**Issue flows.** A definition or specification change issue: `triage` → `ready` (wording proposed) →
`approved` → `applied`. Implementation issues cut by decomposition start at `ready` and need no
`approved` to start: `ready` → `in-progress` → `implemented` → `in-review` → `approved` (a person; the
gate before merge) → `verified` (set by `sdd-verify` when it merges) → closed. A bug enters at `triage`
and reaches `ready` through `diagnosed`, or waits at `spec-gap` while a layer above the code is
corrected.

**Issue types.** Definition: feature, change-request, correction, clarification, spike.
Specification: requirement, revision, correction, clarification, architecture. Implementation:
feature, bug, test, spec-sync. Which stage's gate applies, and whether it is automatic, is the
review policy's business (`sio-policy need review-policy`).
