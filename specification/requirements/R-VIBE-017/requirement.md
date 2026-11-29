---
id: R-VIBE-017
title: Graduation readiness check
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 17
source: [F-VIBE-8]
reverse_engineered: true
hash: 08bc7f753f2a
---

C1: `vio graduate --check` MUST report `checks`, each with `name`, `ok` (true, false, or null when it cannot be decided) and `detail`, and `ready` (no check is false) and `failing` (the names of the false checks).
C2: The checks MUST be, in order: "main worktree clean" (a changed `.specitout/run.json` allowed), "docs worktree clean", "vio-docs check (every tier, requires acyclic)", "no suspect citations", "no open drafts", "every feature has acceptance criteria", "every requirement has a test case", "design coverage (features served, screens reached, use cases complete)" only with a design tier, "implementation site has module pages", "ledger: nothing pending", "no open clarification questions", "health not red", and "tests pass" only with `--run-tests`.
C3: "every feature has acceptance criteria" MUST fail when a feature has no `AC` clause or there is no feature, and "every requirement has a test case" when a requirement has no `TC-*.md` file or there is no requirement.
C4: "implementation site has module pages" MUST pass only with more than two pages under `implementation/narrative/`.
C5: The design coverage check MUST fail when `vio-docs coverage --tier design` fails or prints a warning, quoting up to eight warnings.
C6: "no open clarification questions" MUST be null when the issue client cannot be read.
