# Tier A item format

Tier A (`definition/`,
<!-- only: specitout -->
`spec/`)
<!-- /only -->
<!-- only: vibeitout -->
`specification/`)
<!-- /only -->
is the source of truth. Tier B (`docs/`, `mkdocs.yml`) is compiled
from it by `sio-docs build` and never edited; the guard refuses such edits.

**An item** is a folder named by its ID: a primary clause file (`requirement.md`, `element.md`,
`entity.md`, `decision.md`, `design.md`, `view.md`), `prose.md`, and its tracked files (tests, use
cases, layouts, interfaces). `base.md` and `CR-n.md` are history, written only by `sio-docs record`.

**Front matter** is flat: `key: value` or `key: [a, b]`. Authored keys: `title`, `status`, `page`,
`slot`, `order`, `source`, `requires`, `uses`, `constrained_by`, `realizes`, `constrains`, `scope`,
`applies_to`, `decisions`, `design`, `reverse_engineered`. `design:` names the design items or clauses
a requirement implements (`[DLG-DEF-02.E3, UXR-GEN-003]`); a requirement of UI behaviour has one. Tool keys, never written by hand: `version`, `rev`, `hash`, `refs`.

**Prerequisites** (`requires: [ID, …]`, P72): the items that must exist and work before this one can be
built or verified — features for a feature, requirements (or `A-`/`M-` items) for a requirement. Whole
items only, never a clause; another project's item is qualified (`Lib:R-X-001@1.2`). Name only direct
prerequisites, not their prerequisites. It is normative: changing it needs a change record. `check`
refuses an unresolved, self-referencing, retired or cyclic prerequisite. Use `sio-docs order` to sequence
work and give issues the matching `--depends-on`. Not the same as `affects` (what a definition change
alters), `constrained_by` (the architecture a requirement stands on) or `source` (where it came from).

**Clauses**: one obligation per line, `<label>: <text>`; continuation lines indented two spaces.
RFC 2119 keywords only in clauses. One obligation per clause, cross-references by ID only. Give a new
clause the next unused number of its prefix; a deleted label is never reused. The EARS subject of a
`C` clause names a registered component (an `A-` element, or a component the narrative registers).

**Clauses and prose agree.** The clause file is normative; `prose.md` explains it for readers —
rationale and examples — and never adds an obligation. Change both in the same draft.

**Status**: `draft` (until first release) · `active` · `retired` · `removed`. Implementation progress
(planned, in progress, implemented) belongs to issues and trace, never to items. `reverse_engineered:
true` marks a requirement written after the code it describes.

**Placement**: `page:` names the narrative page by its page ID — a path only during migration —
`slot:` the `<!-- slot: x -->` marker on it, `order:` the position. Indexes, the feature map, page
versions, revision rows, diagrams and the change history are generated; never write them by hand.

**Scoped items**: a design, element, entity or view serving one feature or requirement lives in that
item's folder and names it in `scope:`.
<!-- only: specitout -->
Promotion and the other scope rules: `sio-policy need architecture`.
<!-- /only -->
