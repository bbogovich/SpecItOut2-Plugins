---
id: R-DOCS-001
title: Item identity and front matter
status: active
version: 0.7.1
rev: 1
page: DOCS.1
slot: reqs
order: 1
hash: a57029670625
source: [F-DOCS-1]
constrained_by: [A-DOCS-2]
reverse_engineered: true
refs: [R-DOCS-003, R-DOCS-006]
---

C1: The item engine MUST treat as an item every folder below a tier's source folder that holds the primary file of one of the tier's collections (its `file` in `.specitout/docs.json`) and whose name matches the tier's `id_pattern` (default `^[A-Z]+(-[A-Z0-9]+)*-\d+[a-z]?$`), ignoring folders inside a `.draft/` folder.
C2: The item engine MUST stop with `duplicate item id <ID>: <folder> and <folder>` when two folders of one tier have the same name.
C3: The item engine MUST read front matter only from a file that starts with a `---` line, up to the next `---` line, skipping blank lines and lines starting with `#`.
C4: The item engine MUST read a value written `[a, b]` as a list split at commas outside double quotes, `~` or an empty value as null, and a value starting with `"` as a JSON string.
C5: When writing front matter, the item engine MUST write null as `~` and quote a scalar as a JSON string when it is empty, starts with a space or one of the characters ``[]{}#&*!|>'"%@`,-``, contains `: ` or ` #`, or ends with a space.
C6: The item engine MUST treat `id`, `version`, `rev`, `hash`, `date`, `refs` and `pins` as tool keys and `slot` and `order` as placement, and leave both out of the content hash (R-DOCS-003) and of a change record's operations (R-DOCS-006).
C7: `record` MUST set `refs` to the sorted IDs that the clauses cite (prefixes `R`, `F`, `A`, `M`, `UC`, `UX`, `ADR`, `FL`, `SCR`, `DLG`, `UXR`, `UXD`, `UXQ`, with or without an area code), without the item's own ID, and remove the key when there are none.
