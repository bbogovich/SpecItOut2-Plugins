---
id: M-VIBE-2
title: Prototype manifest (.specitout/sdd.json)
status: active
version: 0.2.0
rev: 0
page: ARCH.VIBE
slot: entities
order: 2
reverse_engineered: true
hash: 3cc16f4ee1f5
---

F1: project: string — the prototype's name (`--name`)
F2: kind: "prototype" — what makes VibeItOut's commands recognize the repository
F3: forge: string — `--forge` (default `none`)
F4: docs: {branch, worktree, tiers} — the docs branch, its worktree relative to main, and the tiers in order
F5: tiers: object — per item tier `{repository, source, version, docs, docsPrefix}` (in the docs worktree), and `implementation: {repository: "."}`
F6: spec: string — `<worktree>/docs/specification`, the compiled specification
F7: review: {preset: "prototype"}
F8: health: {audit_every, thresholds} — `thresholds` is `"defaults"` or an object of overrides (R-VIBE-016)
F9: labels: list — the extra label `refactor`
F10: implementation: object — the template's block (`build`, `test`, `profiles`, …) and `site: {branch, worktree}`
I1: `kind` MUST be `prototype` for `scripts/vibe.py` to treat the folder as a prototype.
I2: `docs.tiers` MUST list `design` only when the prototype was made with a design tier.
I3: The manifest MUST live on the code branch at `.specitout/sdd.json`, never in the docs worktree.
