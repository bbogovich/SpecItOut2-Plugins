---
id: F-DOCS-1
title: Documents kept as items with numbered clauses
status: active
version: 0.2.0
rev: 0
page: FEAT.DOCS
slot: features
order: 1
hash: 734e86b0302a
source: [SRC-5, SRC-18]
reverse_engineered: true
---

G1: Prose pages are costly for an agent to load and imprecise to compare; the documents of a definition, design or specification need a form that can be read, cited and changed one obligation at a time.
C1: Each document tier (definition, design, specification) is a source folder of items, one folder per item named by its ID, holding a clause file, `prose.md` and the item's tracked files (test cases, use cases, mockups).
C2: An item's front matter is flat — `key: value` or `key: [a, b]` — so it parses without a YAML library and cannot hold a structure the tool would misread.
C3: Each obligation is one clause line `<label>: <text>`, whose label (`C3`, `AC2`, `F1`) is permanent and cited as `<ID>.<label>`.
C4: An author or agent creates an item with `sio-docs new` (`vio-docs new` in a prototype), which writes its folder from the tier's template and places it on a narrative page and slot.
C5: Each tier's collections and their templates come from `.specitout/docs.json`, which project initialization writes from the plugin's tier templates.
C6: Each tier keeps its own source folder and its own `VERSION`; tiers sharing a repository never share a version.
AC1: `sio-docs new R-GEN-001 --tier spec --title "…"` creates `requirements/R-GEN-001/requirement.md` with `status: draft`, `version: pending`, `rev: 0` and the template's clauses, and a `prose.md`.
AC2: `sio-docs new` refuses an ID whose area code is not in the tier's `areas.md`, and an ID whose folder already exists.
AC3: An item's content hash ignores its tool keys and its placement, so moving an item to another slot or order changes no hash.
A1: F-DOCS-2, F-DOCS-4 (they record and publish the items).
