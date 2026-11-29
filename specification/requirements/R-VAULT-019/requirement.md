---
id: R-VAULT-019
title: Near-copies are refused and corrections supersede
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 19
source: [F-VAULT-5]
constrained_by: [A-VAULT-4, A-VAULT-5]
requires: [R-VAULT-013]
reverse_engineered: true
hash: db601418437d
---

C1: When vectors are available, `capture`, `memory`, `trouble` and `edit` MUST embed the note about to be written and compare its note vector with every other note's; a note at or above the model's duplicate level (snowflake-arctic-embed-m-v1.5 0.944, bge-small-en-v1.5 0.97) MUST be refused with `Near-copy of an existing note: <path> (similarity …). Nothing was written.`, unless `--allow-similar` is given.
C2: Below the refusal, the result MUST list in `similar` up to three notes at or above the model's suggest level (0.714, 0.85), and name in `nearCopy` the closest note at or above its near-copy level (0.809, 0.90), advising to supersede or update it or to link it with `extends`.
C3: Without vectors the write MUST proceed and the result MUST carry `similarity: "unchecked: <reason>"`; a failure of the check itself MUST never block a write.
C4: `--supersedes <old>[,<old>]` MUST write `supersedes:` in the new note and set `status: superseded` and `updated` on each old note, changing no other line, and MUST leave those notes out of the near-copy comparison.
C5: A supersedes target that is no note, the new note itself, read-only, or already superseded or wrong MUST be skipped and listed in `supersedeSkipped`.
C6: `sio-vault superseded [--types memory,decision,troubleshooting|all|<t,…>]` MUST list, writing nothing, the notes a `supersedes` link, its `superseded-by` inverse or a `supersedes:` field names that are not yet superseded or wrong, of the memory, decision and troubleshooting types by default; `--apply` MUST set their status and re-index them, never in a read-only area.
