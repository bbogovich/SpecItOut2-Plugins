---
id: M-DOCS-1
title: Item folder
status: active
version: 0.2.0
rev: 0
page: ARCH.DOCS
slot: entities
order: 1
hash: 7682cccf406c
reverse_engineered: true
---

F1: id: string · key — the folder's name, matching the tier's `id_pattern`
F2: primary: file — the collection's clause file (`requirement.md`, `element.md`, `entity.md`, `decision.md`, …): front matter and clauses
F3: prose: file — `prose.md`, the readers' text
F4: tracked: files — test cases, use cases, mockups and other files with the tier's tracked suffixes
F5: base: file — `base.md`, the item before its first recorded change, as one bundle
F6: status: enum — `draft`, `active`, `retired` or `removed`
F7: version: string — `pending`, or the version of the item's last change
F8: rev: int — the number of change records
F9: hash: string — the content hash, 12 hexadecimal digits
F10: pins: list — `<tier>@<version>` per upstream tier (and its own tier after a repin)
F11: aliases: list — former IDs, kept by a rename
F12: page: string — a page ID (or a path ending `.md`); `slot` and `order` place it on the page
R1: records: → M-DOCS-2 (0..*) — its change records, `CR-1.md` to `CR-<n>.md`
I1: `rev` MUST equal the number of change records, numbered 1 to n.
I2: `base.md` followed by the change records MUST replay to the current files.
I3: A `.draft/` folder inside it holds an open draft, never part of the item's state.
