---
id: R-LIFE-012
title: Change apply
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-4, SRC-18]
requires: [R-LIFE-010, R-LIFE-011]
reverse_engineered: true
hash: 90dfec4309f0
---

C1: `sio change apply ISSUE` MUST refuse while any draft is open, with `open drafts remain — record or discard them first (sio change validate)`.
C2: The review policy MUST be the manifest's `review.specify`, else `review.default`, else `auto` for the presets `full-automatic` and `prototype` and `required` otherwise.
C3: Unless the policy is `none` or `auto`, or the project is a prototype, apply MUST refuse an issue without the label `approved`, with a message `#<n> is not approved — …; nothing released`.
C4: Apply MUST run `sio-docs release --pending --bump B --summary S --issues #<n>` (`--bump` defaulting to `minor`), then build, then check, and MUST stop with `released <version> but check failed` when the check fails.
C5: Unless `--no-git`, apply MUST commit every change with the message `<project> <version>: <summary>` (the summary followed by ` (#<n>)` when it does not cite the issue) and a body `Change: #<n>`.
C6: When the current branch is `change/<n>`, apply MUST check out `main`, merge the branch with `--no-ff` as `Merge change/<n>: <version>`, tag it `change-<n>` and delete the branch.
C7: Apply MUST then label the issue `applied` and close it as `completed`.
C8: Apply MUST print JSON with `version`, `check` `OK`, `git` (when committed) and `next` (hand off downstream with `sio handoff`).
<!-- file: TC-1.md -->
---
id: TC-1
title: Apply
verifies: [C1, C2, C3, C4, C5, C6, C7, C8]
---

No automated test yet. In a consolidated project with the `standard` preset: with an open draft apply is refused;
without `approved` it is refused and `VERSION` is unchanged; after labelling `approved`, apply prints the new
version and `check: OK`, `git log main` shows `Merge change/<n>: <version>`, `git tag` lists `change-<n>`, the
branch is gone and the issue is closed with the label `applied`. In a prototype no `approved` label is needed.
<!-- file: prose.md -->
One approved change set is one release. The approval is a person's label unless the review preset makes the
gate automatic.

Migrated from F-FLOW-2 C11 and C12 and F-PIPE-2 C6 of the earlier definition (SRC-18): apply releases, tags,
deletes the branch and closes the issue; binding the approval to a commit hash was not built.
