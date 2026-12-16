---
id: R-DOCS-019
title: Suspect citations
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 19
hash: f177602167dd
source: [F-DOCS-7]
constrained_by: [A-DOCS-4]
requires: [R-DOCS-018]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: `suspects` MUST report a citation within the tier, in any of `requires`, `constrained_by`, `source`, `uses`, `serves`, `realizes`, `screens`, `persona`, `flow`, `uxr`, `satisfies`, `over`, `applies_to`, `affects` and `design`, when the cited item's last change is in a later version than the version the citing item was last seen at, unless the cited item is pending.
C2: An item's last change MUST be the version of its newest released record that is not a rename, else the version it was created at; it was last seen at that version, or at a later pin of its own tier.
C3: `suspects` MUST report a `constrains` citation on the constrained item, as `constrained_by` with `implied: true`, when the constrained item does not name the constraint itself and the constraint changed after the constrained item was last seen; when both sides declare the link, only the `constrained_by` side counts.
C4: `suspects` MUST report a citation of an upstream item when that item changed after the citing item's pin of its tier, and a citation of one clause (`<ID>.<label>`) only when that clause's text differs from its text at the pin.
C5: `suspects` MUST list as unpinned, `<item> <key> <ref>: no pin of <tier>`, a citation of an upstream tier the item has no pin of.
C6: `suspects` MUST report the parts of a scoped citation `<ID> (E5 I3)`.
C7: `suspects --json` MUST print `{"suspects": [...], "unpinned": [...]}`, each suspect with `item`, `at`, `key`, `cites`, `target`, `tier`, `changed` and `parts`; the text form MUST print `<item>@<at> <key> <cites> changed @<changed>`, with ` — affects <parts>` when there are parts, then `# unpinned: …` lines and `# <n> suspect citation(s)`.
