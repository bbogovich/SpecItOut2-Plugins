---
id: R-PLUG-017
title: Guarding edits
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 17
source: [F-PLUG-4]
constrained_by: [A-PLUG-4, M-PLUG-2]
requires: [R-PLUG-016]
reverse_engineered: true
hash: be6a91ec4893
---

C1: The policy guard MUST deny an edit to a path under a generated prefix, each prefix being the `docs` folder of `.specitout/docs.json` (default `docs`) joined with a tier's `docs_prefix`, and to `mkdocs.yml` when such a prefix exists, naming `sio-docs build`.
C2: The policy guard MUST deny an edit to `ledger/R-<id>.md` or `requirements-status.md`, naming `sio-docs ledger record`.
C3: The policy guard MUST deny an edit to `base.md` or `CR-<n>.md` inside an item folder as change history.
C4: The policy guard MUST deny an edit to a file of an item folder (one holding `requirement.md`, `element.md`, `entity.md`, `decision.md`, `design.md` or `view.md`) outside its `.draft/`, naming `sio-docs draft <id>`, unless the item's primary file has `version: pending` and `rev: 0` in its first 600 characters.
C5: The policy guard MUST deny an edit to a project-relative path matching a `paths` pattern of a topic not marked for the context, naming `sio-policy need <topics>`.
C6: An edit to a file outside `.specitout/`, `.claude/`, `docs/`, `spec/`, `definition/`, `site/` and the top-level `*.md` files MUST also require every topic in `implementation.profiles` of `.specitout/sdd.json`.
C7: The policy guard MUST allow an edit to a path outside the project root.
<!-- file: TC-1.md -->
---
id: TC-1
title: Refused edits
verifies: [C1, C2, C3, C4]
---

`SpecItOut/tests/test_policy_guard.py`: "generated docs refused", "change history refused", "released item
outside a draft refused", "ledger files are refused". C4's pending exemption: no automated test yet (check:
an item whose `requirement.md` has `version: pending` and `rev: 0` is editable with its policies loaded).
<!-- file: TC-2.md -->
---
id: TC-2
title: Edits that need policies
verifies: [C5, C6, C7]
---

`SpecItOut/tests/test_policy_guard.py`: "draft edit needs format and change policies", "draft edit allowed
once loaded", "scoped model draft needs the architecture policy", "source edit needs the project's
profiles", "README edit is exempt from profiles". C7: no automated test yet.
<!-- file: prose.md -->
C1 to C4 are refusals that no policy lifts: the file is written by a tool. A pending item (not yet released)
is edited in place, as VibeItOut's new items are.
