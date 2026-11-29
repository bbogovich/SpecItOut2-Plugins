---
id: R-LIFE-003
title: Init dry run, apply and the files it writes
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-1, SRC-17]
requires: [R-LIFE-001, R-LIFE-014]
reverse_engineered: true
hash: 08884b4a30c7
---

C1: Without `--apply`, `sio init` MUST write nothing and print JSON with `"dry_run": true`, the `layout`, `write` (per repository, the files that do not exist yet), `exists_untouched` (files that exist and would be kept) and `implementation`.
C2: `sio init` MUST refuse, before writing anything, when a repository's existing `.specitout/sdd.json` already declares one of the tiers to be placed there, or declares no tiers, with the message `<path> already declares <tiers> — refusing (R-INIT-*); nothing written`.
C3: On `--apply`, init MUST create each repository folder, run `git init` where it has no `.git`, and keep every existing file except `.specitout/sdd.json` and the files a template overlays (R-LIFE-006).
C4: Each repository's manifest MUST hold `project` (the folder name), `kind`, `forge` (from `--forge`, default `none`), `tiers` (each with its relative `repository`, and for a document tier held there its `source`, `version`, `docs` and `docsPrefix`), `review` `{"preset": "standard"}` and `specVersion` `null`.
C5: A repository holding document tiers MUST get `.specitout/docs.json` with `docs` and `tiers` (the specification keyed `spec`) and a `site` path.
C6: A repository holding more than one document tier MUST get one `site.yml` whose nav has a section per tier (`Home` and `Change history` pages, and an outline marker for the design) and MUST drop the tiers' own `site.yml`; `docsPrefix` MUST be `<tier>/`.
C7: After writing, init MUST run `sio-docs build` in every repository with `.specitout/docs.json`.
C8: `--brief <file>` (repeatable) MUST ingest the files into the new definition as one batch titled `Project brief` (R-LIFE-014) and report it under `brief` with a `next` step naming the `sdd-ingest` skill.
C9: On `--apply`, init MUST print JSON with `"applied": true`, `written`, `implementation`, `shared_design` and `brief`.
C10: A new definition and a new specification MUST start at `0.1.0`, and a new design at `0.0.0`.
