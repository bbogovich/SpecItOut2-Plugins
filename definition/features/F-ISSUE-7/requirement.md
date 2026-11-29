---
id: F-ISSUE-7
title: Choosing, creating or migrating to a forge
status: active
version: 0.2.0
rev: 0
page: FEAT.ISSUE
slot: features
hash: 5e5c860774f3
source: [SRC-8, SRC-3, SRC-18]
order: 7
reverse_engineered: true
---

G1: A project that starts local may later want its issues on a forge with every number kept, and only the developer decides that.
C1: When the origin remote is on GitHub or a known Gitea host and the manifest has not chosen, the client reports the forge as undecided and refuses to create issues until the developer chooses.
C2: The developer can decline (stay local, asked no more) or migrate.
C3: Migration moves every issue to the forge under the same number, or refuses; an interrupted migration resumes.
C4: A project with no remote can have its repository created on GitHub or Gitea with the signed-in CLI, pushed, and named as its forge in one step.
AC1: In an undecided project, `sio issues create` exits 1 with `forge_undecided: true` in the error document.
AC2: After `sio issues forge --decline`, sdd.json has `"forgeChoice": "declined"` and issues are created locally.
AC3: `sio issues migrate --to github` changes nothing; with `--apply` every local #n becomes forge #n, and then sdd.json names the forge.
AC4: Migration into a repository that already has a pull request is refused and changes nothing.
