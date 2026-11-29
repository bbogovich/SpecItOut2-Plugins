---
id: R-LIFE-006
title: Implementation bootstrap at init
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-2, SRC-17]
requires: [R-LIFE-004, R-LIFE-005, R-LIFE-003]
reverse_engineered: true
hash: 885aa45d2ed9
---

C1: With `--impl-kind`, init MUST use `--template` or else the best match for the kind, platforms, framework and language, and MUST refuse an unknown template with a message starting `no template '<id>'`.
C2: The profiles MUST be the template's `profiles` (or `impl-common`) followed, without duplicates, by those the kind, the language, each platform and the framework imply, and `impl-mobile` when `--targets` names `mobile` or `tablet`.
C3: The manifest's `implementation` block MUST record `kind`, `language`, `platforms`, `framework`, `targets` (each from the answers, else the template), `dependencies` (each `--deps` name with `"evaluated": false`), `template`, `profiles`, `build`, `test` and `site` `{"branch": "docs", "worktree": "../<repository>.docs"}`.
C4: The implementation's `.specitout/docs.json` MUST hold a `ledger` with the `dir`, `site`, `spec` and `costs` paths relative to the repository and `collections` `["requirements"]`.
C5: On `--apply` without `--no-scaffold`, init MUST run the template's `scaffold` commands first, remove its `remove` paths, write the template's files over the result, then run its `post` commands; each command MUST run in the repository with no standard input and `CI=1`, `NG_CLI_ANALYTICS=false`, `NEXT_TELEMETRY_DISABLED=1`, `DOTNET_CLI_TELEMETRY_OPTOUT=1` and `DOTNET_NOLOGO=1`.
C6: A command whose program is not installed MUST be reported as `{"ok": false, "error": "<program> not installed — run it later"}` and MUST NOT stop init.
C7: Over a scaffolder's output, init MUST merge `.gitignore` lines and MUST put its own `CLAUDE.md` first with the scaffolder's under `## From the scaffolder`.
C8: Init MUST commit the implementation as `Initialize <name> (<template>)` and, when `../<repository>.docs` does not exist, MUST add it as a worktree on a new orphan branch `docs` holding the `docs-site` files, committed as `Implementation site for <name>`.
C9: The `implementation` report MUST give `template`, `status`, `verified`, `notes`, `profiles`, `scaffold`, `post`, `missing_tools`, `docs_worktree` and `site_files`, and after `--apply` `scaffold_run`.
