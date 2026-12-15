---
id: R-LIFE-012
title: Change apply
status: active
version: 0.5.1
rev: 2
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-4, SRC-18, SRC-21]
requires: [R-LIFE-010, R-LIFE-011]
reverse_engineered: true
hash: 9b4f9be1c266
---

C1: `sio change apply ISSUE` MUST refuse while any draft is open, with `open drafts remain — record or discard them first (sio change validate)`.
C2: The review policy MUST be taken for each tier holding a pending record or a new item, from the manifest's `review.define` (definition), `review.design` (design) or `review.specify` (specification), else `review.default`, else `auto` for the presets `full-automatic` and `prototype` and `required` otherwise; when several tiers are pending, the strictest (`required` before `auto` before `none`) MUST hold.
C3: Unless the policy is `none` or `auto`, or the project is a prototype, apply MUST refuse an issue without the label `approved`, with a message `#<n> is not approved — …; nothing released`.
C4: Apply MUST run `sio-docs release --pending --bump B --summary S --issues #<n>` (`--bump` defaulting to `minor`), then build, then check, and MUST stop with `released <version> but check failed` when the check fails.
C5: Unless `--no-git`, apply MUST commit every change with the message `<project> <version>: <summary>` (the summary followed by ` (#<n>)` when it does not cite the issue) and a body `Change: #<n>`.
C6: When the current branch is `change/<n>`, apply MUST check out `main`, merge the branch with `--no-ff` as `Merge change/<n>: <version>`, tag it `change-<n>` and delete the branch.
C7: Apply MUST then label the issue `applied` and close it as `completed`.
C8: Apply MUST print JSON with `version`, `check` `OK`, `git` (when committed) and `next` (hand off downstream with `sio handoff`).
