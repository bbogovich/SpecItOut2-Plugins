# Change control

Every change to a released item is a **draft** recorded as a **change record**; the steps are
scripted, so never do them by hand.

1. **Start** — `sio change start <issue> <ID…> [--new ID=collection:page:slot:title]`
<!-- only: specitout -->
   opens branch `change/<issue>` and
<!-- /only -->
   drafts each item into `<item>/.draft/` (new items are created as drafts).
2. **Edit the draft** — whole files: clauses, `prose.md`, tests, use cases, layouts. Keep labels.
3. **Record** — `sio change record <issue> --kind <kind> --summary "<one line, citing the issue>"`
   writes `CR-n.md` for every drafted item (and `base.md` on an item's first change).
4. **Validate** — `sio change validate`: no open drafts, `sio-docs check` clean, suspects listed.
<!-- only: specitout -->
   The reviewer agent posts its checklist as an issue comment. One automated revision round.
5. **Approve** — a person applies `approved` to the issue (or the review preset says it is automatic).
6. **Apply** — `sio change apply <issue> --bump <b> --summary …` releases, builds, checks,
   commits, merges and tags the branch, then labels and closes the issue.
<!-- /only -->
<!-- only: vibeitout -->
5. **Release** — nobody approves, and there is no change branch: `vio-docs release --bump <b> --tier <tier>`,
   then `vio commit` (policy `vibe-flow`), which commits the documents on `docs` and the code on `main`.
<!-- /only -->

**New items** have no history until their first release: that release drops the `base.md` and `CR-n.md`
recorded while the item was pending, so it is new at that version. An item released with such records
by an older tool fails `check` with drift; `sio-docs collapse <ID>` repairs it (never delete records by hand).

**Record kinds**: `additive` (definition tiers only), `revision`, `correction`, `clarification`,
`editorial`, `retire`. A record names its base hash and is refused on any other state; a draft
whose item moved meanwhile is re-drafted on the new state, and goes back to review only if its own
text changed.

**Drafts from the design tools.** MockItOut (design items) and ArchItOut (architecture) write
`.draft/` folders, never released items. `sio change drafts` lists them with the files they change;
`sio change start <issue> <IDs…>` adopts them under an issue (the drafts are kept), then
<!-- only: specitout -->
review, record and approval
<!-- /only -->
<!-- only: vibeitout -->
record and release
<!-- /only -->
run as for any draft.

**A change set** is the records released together. One change set is one release. A
**correction** is a change set whose issue has type `correction`; the issue is its batch key.

**Never**: edit `base.md` or `CR-*.md`; edit a released item outside `.draft/`;
<!-- only: specitout -->
release without approval unless the review preset makes the gate automatic; mix two issues' changes on one branch.
<!-- /only -->
<!-- only: vibeitout -->
mix two issues' changes in one commit.
<!-- /only -->
