---
id: R-PLUG-017
title: Guarding edits
status: active
version: 0.5.0
rev: 1
page: PLUG.1
slot: reqs
order: 17
source: [F-PLUG-4, SRC-21]
constrained_by: [A-PLUG-4, M-PLUG-2]
requires: [R-PLUG-016]
reverse_engineered: true
hash: 2b684254d814
pins: [specification@0.5.1]
---

C1: The policy guard MUST deny an edit to a path under a generated prefix, each prefix being the `docs` folder of `.specitout/docs.json` (default `docs`) joined with a tier's `docs_prefix`, and to `mkdocs.yml` when such a prefix exists, naming `sio-docs build`.
C2: The policy guard MUST deny an edit to `ledger/R-<id>.md` or `requirements-status.md`, naming `sio-docs ledger record`.
C3: The policy guard MUST deny an edit to `base.md` or `CR-<n>.md` inside an item folder as change history.
C4: The policy guard MUST deny an edit to a file of an item folder (one holding `requirement.md`, `element.md`, `entity.md`, `decision.md`, `design.md` or `view.md`) outside its `.draft/`, naming `sio-docs draft <id>`, unless the item's primary file has `version: pending` and `rev: 0` in its first 600 characters.
C5: The policy guard MUST deny an edit to a project-relative path matching a `paths` pattern of a topic not marked for the context, naming `sio-policy need <topics>`.
C6: An edit to a file outside `.specitout/`, `.claude/`, `docs/`, `spec/`, `definition/`, `site/`, the folder of any tier named in `.specitout/docs.json` and the top-level `*.md` files MUST also require every topic in `implementation.profiles` of `.specitout/sdd.json`.
C7: The policy guard MUST allow an edit to a path outside the project root.
