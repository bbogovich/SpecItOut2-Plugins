---
id: F-VAULT-7
title: Projects as note metadata
status: active
version: 0.9.0
rev: 1
page: FEAT.VAULT
slot: features
order: 7
source: [SRC-13]
reverse_engineered: true
hash: 64b8c2a5be27
---

G1: Project work must be findable by project without abusing topic keywords, and each note must say which projects it belongs to.
C1: A note lists its projects in `projects:`; the ids are defined in the vault's project inventory, `Projects/projects.md`.
C2: `--project a,b` keeps the seeds of a query to notes in any of the named projects, while expansion still reaches general notes.
C3: A capture without `--project` takes the project of the working directory; `--project none` marks a note as not project work.
C4: `sio-vault projects` lists the inventory with note counts and the ids notes carry that it does not define; `projects backfill` proposes corrections and applies a reviewed plan.
AC1: `--project <alias>` scopes a query as the project the alias names.
AC2: A capture in a folder that matches an inventory project writes that project's id in `projects:` and says it was inferred.
AC3: `--project nosuch` exits 2 naming the nearest ids.
AC4: With a related project registered, `--project <id>` also returns that project's notes, and `--project-strict` does not.
