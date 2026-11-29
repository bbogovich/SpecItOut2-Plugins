---
id: F-LIFE-2
title: Bootstrap an implementation from a template
status: active
version: 0.2.0
rev: 0
page: FEAT.LIFE
slot: features
order: 999
source: [SRC-7, SRC-17, SRC-18]
reverse_engineered: true
hash: 292efebf5f03
---

G1: An implementation repository starts without the structure, conventions and practices its kind and platform need, so each project reinvents them and agents guess.
C1: The developer lists, shows and ranks bootstrap templates for an implementation (`sio templates list | show | match`).
C2: Initialization records the implementation's kind (app, library, cli, service, other), language, platforms, framework, targets and expected dependencies in the manifest.
C3: The chosen template creates the project's initial structure, its README, CLAUDE.md, `.gitignore` and shareable `.claude/settings.json`; where the platform has its own scaffolder, that runs first and the template's files go over its output.
C4: The policy profiles that govern the project's source (`impl-*`) follow from the answers and are recorded in the manifest.
C5: The implementation documentation site is created on a `docs` branch checked out as the worktree `../<name>.docs`, never on the main branch.
C6: The kind `other` gives a generic repository.
AC1: `sio templates match --kind app --platform web` ranks `web-generic` first, and `generic` is always the last match.
AC2: An implementation initialized with `--impl-kind service --lang rust --framework axum` uses `rust-service` and records the profiles `impl-server`, `impl-rust` and `impl-headless`.
AC3: After `sio init … --impl-kind cli --apply`, the implementation repository has a commit, and its `docs` branch is checked out beside it as `<name>.docs`.
