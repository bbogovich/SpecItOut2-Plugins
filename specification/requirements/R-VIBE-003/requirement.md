---
id: R-VIBE-003
title: Prototype manifest and documentation configuration
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 3
source: [F-VIBE-1]
constrained_by: [M-VIBE-2]
reverse_engineered: true
hash: 18e96c7f83ba
---

C1: `vio init` MUST write `.specitout/sdd.json` on the code branch as M-VIBE-2 describes, with `kind: "prototype"`, `docs: {branch: "docs", worktree: "../<docs folder>", tiers}`, `review: {preset: "prototype"}` and `health: {audit_every: 10, thresholds: "defaults"}`.
C2: The tiers MUST include `design` between `definition` and `specification` when `--design yes` is given, or when `--design auto` is given and `--impl-kind` is not `library`, `cli` or `service`; otherwise they MUST be `definition`, `specification`, `implementation`.
C3: The docs worktree MUST receive the tier templates of the definition, the design (when included) and the specification, with `{{name}}` replaced by the project name and SpecItOut's command names (`sio`, `sio-docs`, `sio-policy`, `sio-cost`, `sio-delegate`) rewritten to VibeItOut's (`vio`, `vio-docs`, …); the design's render templates (`design/templates/`) MUST NOT be copied.
C4: The docs worktree MUST receive `.specitout/docs.json` with one tier entry per manifest tier in the same order; the definition's `external_prefixes` MUST include `R-`, `A-`, `M-`, `ADR-` and `TC-`, and the specification's `F-`, `SRC-`, `UC-` and `UX-`, plus the design prefixes (`SCR-`, `FL-`, …) when there is a design tier.
C5: With a design tier, its `docs.json` entry MUST name `upstream: ["definition"]`, and the definition MUST have no `design` collection.
C6: `.specitout/docs.json` MUST configure the ledger in `implementation/ledger` for the specification's `requirements`, and the implementation tier with the page version key `impl_version`.
C7: The docs worktree MUST receive one `site.yml` whose navigation has Definition, Design (the design outline, when included), Specification and Implementation sections, and the pages `implementation/narrative/index.md` (naming the build and test commands) and `implementation/narrative/architecture/index.md`.
C8: The docs worktree's `.gitignore` MUST list `site/`, `.tt-check/`, `.cache/`, `.venv/` and `.DS_Store`.
