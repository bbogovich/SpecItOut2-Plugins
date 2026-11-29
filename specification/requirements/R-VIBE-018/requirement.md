---
id: R-VIBE-018
title: Freezing a prototype
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 18
source: [F-VIBE-8]
constrained_by: [M-VIBE-1, ADR-VIBE-4]
reverse_engineered: true
hash: 41fff8ea2744
---

C1: `vio graduate --freeze` MUST name the tags `proto-v<definition version>` for `main`, `proto-v<definition version>-docs` for the docs branch and, when an `issues` branch exists, `proto-v<definition version>-issues`, using `0.0.0` when the definition has no version.
C2: `vio graduate --freeze` MUST be refused ("cannot freeze: …") when a worktree has uncommitted changes other than main's `.specitout/run.json`, when one of the tags exists, or when the run is playing or pausing.
C3: Without `--apply`, `vio graduate --freeze` MUST create nothing and print `dry_run: true`, the planned `tags`, the tier versions and `known_gaps`.
C4: With `--apply`, `vio graduate --freeze` MUST create annotated tags on `main`, the docs branch and `issues`.
C5: It MUST then record `frozen` in the run state, with `tag`, `docs_tag`, `issues_tag` (when tagged), `at`, the tier versions, `known_gaps` (one per `--known-gap`) and a `health` snapshot (`status`, `advice`, `churn_hot`, `large_files`, `duplicate_blocks`, `todo`, `unstable_items`, `since_refactor`, `uncited_files`, `suspects` and the test counts), and set the state `stopped`.
C6: Once frozen, `vio run play`, `vio commit` and a second freeze MUST be refused.
