**Problem.** A change spread over page edits, version files and change-history rows was retyped by hand, so
what was approved and what landed could differ.

**Change.** Change control is scripted: drafts, records and the release are made by commands; a person's
`approved` label is the gate.

Migrated from F-FLOW-2 and F-PIPE-2 of the earlier definition (SRC-18): the working branch while proposed and
apply as one step still hold; change folders, `change.yaml` and approval bound to a commit hash were replaced by
`.draft/` folders and `CR-n.md` records. The adoption of design-tool drafts is migrated from F-DSGN-1 C6.
