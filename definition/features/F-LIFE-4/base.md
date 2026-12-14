---
id: F-LIFE-4
title: Change document items under change control
status: active
version: 0.2.0
rev: 0
page: FEAT.LIFE
slot: features
order: 999
source: [SRC-15, SRC-6, SRC-18]
reverse_engineered: true
hash: 65acce9f0956
---

G1: A change to a released definition, design or specification item must be reviewed as a whole and leave a permanent record, without anyone hand-editing history files.
C1: An author starts a change for an issue (`sio change start`), which drafts the named items, creates new ones and, outside a prototype, works on the branch `change/<issue>`.
C2: The author records every open draft as a change record for the issue (`sio change record`).
C3: A reviewer validates the change: open drafts, the check, suspects and pending records (`sio change validate`).
C4: Once a person has approved the issue (or the review preset makes the gate automatic), the change is applied in one step: released, built, checked, committed, merged, tagged, labelled `applied` and closed (`sio change apply`).
C5: Drafts written by the design tools (MockItOut, ArchItOut) are listed with the files they change and adopted under an issue (`sio change drafts`).
AC1: `sio change apply` refuses an issue without the `approved` label under the `standard` preset, and releases nothing.
AC2: `sio change apply` refuses while any `.draft/` folder is open.
AC3: After `sio change apply` on `change/<n>`, `main` holds a merge commit of that branch, the tag `change-<n>` exists and the branch is deleted.
AC4: A draft made outside any change is listed by `sio change drafts` with the files that differ from the released item.
<!-- file: prose.md -->
**Problem.** A change spread over page edits, version files and change-history rows was retyped by hand, so
what was approved and what landed could differ.

**Change.** Change control is scripted: drafts, records and the release are made by commands; a person's
`approved` label is the gate.

Migrated from F-FLOW-2 and F-PIPE-2 of the earlier definition (SRC-18): the working branch while proposed and
apply as one step still hold; change folders, `change.yaml` and approval bound to a commit hash were replaced by
`.draft/` folders and `CR-n.md` records. The adoption of design-tool drafts is migrated from F-DSGN-1 C6.
