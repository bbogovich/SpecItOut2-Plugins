---
id: R-VIBE-001
title: "Prototype initialization: arguments, dry run and refusals"
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 1
source: [F-VIBE-1]
constrained_by: [A-VIBE-1]
reverse_engineered: true
hash: 2a0ab9132268
pins: [specification@0.7.1]
---

C1: `vio init` MUST require `--name`, `--layout` and `--dir`, MUST accept only `--layout prototype`, and MUST default `--forge` to `none` and `--design` to `auto`.
C2: Without `--apply`, `vio init` MUST write nothing and MUST print a plan with `dry_run: true`, `repository`, `docs_worktree`, `branches`, `tiers`, `design`, `template`, `profiles`, `scaffold`, and the sorted file lists `main` and `docs`.
C3: Without `--existing`, the repository MUST be `<dir>/<name>` and the docs worktree `<dir>/<name>.docs`.
C4: `vio init` MUST refuse, writing nothing, when the repository already holds `.specitout/sdd.json` ("already holds a SpecItOut manifest").
C5: `vio init` MUST refuse, writing nothing, when the docs worktree path exists and is not empty.
C6: The implementation template MUST be chosen by the shared lifecycle's `impl_plan` from `--impl-kind`, `--lang`, `--platform`, `--framework`, `--targets`, `--deps`, `--template` and `--bundle-prefix`; without `--impl-kind` it MUST use the kind `other` and, unless `--template` names one, the template `generic`; a planner failure MUST be a refusal.
C7: With `--apply` and neither `--existing` nor `--no-scaffold`, the template's scaffold commands MUST run in the repository, each only when its first word is on the PATH, the template's files to remove MUST then be deleted, and `scaffold_run` MUST report each command as `{command, ok}`.
C8: `--build CMD` and `--test CMD` MUST replace the template's build and test commands in the manifest's `implementation` block.
