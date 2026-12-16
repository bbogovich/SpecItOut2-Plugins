---
id: R-DOCS-001
title: Item identity and front matter
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 1
hash: 5c7ef3512598
source: [F-DOCS-1]
constrained_by: [A-DOCS-2]
reverse_engineered: true
---

C1: The item engine MUST treat as an item every folder below a tier's source folder that holds the primary file of one of the tier's collections (its `file` in `.specitout/docs.json`) and whose name matches the tier's `id_pattern` (default `^[A-Z]+(-[A-Z0-9]+)*-\d+[a-z]?$`), ignoring folders inside a `.draft/` folder.
C2: The item engine MUST stop with `duplicate item id <ID>: <folder> and <folder>` when two folders of one tier have the same name.
C3: The item engine MUST read front matter only from a file that starts with a `---` line, up to the next `---` line, skipping blank lines and lines starting with `#`.
C4: The item engine MUST read a value written `[a, b]` as a list split at commas outside double quotes, `~` or an empty value as null, and a value starting with `"` as a JSON string.
C5: When writing front matter, the item engine MUST write null as `~` and quote a scalar as a JSON string when it is empty, starts with a space or one of the characters ``[]{}#&*!|>'"%@`,-``, contains `: ` or ` #`, or ends with a space.
C6: The item engine MUST treat `id`, `version`, `rev`, `hash`, `date`, `refs` and `pins` as tool keys and `slot` and `order` as placement, and leave both out of the content hash (R-DOCS-003) and of a change record's operations (R-DOCS-006).
C7: `record` MUST set `refs` to the sorted IDs that the clauses cite (prefixes `R`, `F`, `A`, `M`, `UC`, `UX`, `ADR`, `FL`, `SCR`, `DLG`, `UXR`, `UXD`, `UXQ`, with or without an area code), without the item's own ID, and remove the key when there are none.
<!-- file: TC-1.md -->
---
id: TC-1
title: Items load from the tier; duplicate folders stop the tool
verifies: [C1, C2]
---

Every scenario of `SpecItOut/tests/test_first_release.py` and `SpecItOut/tests/test_pins.py` loads items created with `new` from nested collection folders. Not yet automated: two folders named `R-GEN-001` in one tier make any command stop with `duplicate item id R-GEN-001: …`, and a folder `x/.draft/R-GEN-002/requirement.md` is not loaded. No automated test yet.
<!-- file: TC-2.md -->
---
id: TC-2
title: Front matter round trip
verifies: [C3, C4, C5]
---

`dump_fm({'a': 'x: y', 'b': ['p', 'q r'], 'c': None, 'd': '', 'e': '-x'})` in `shared/lib/sio_docs.py` writes `a: "x: y"`, `b: [p, q r]`, `c: ~`, `d: ""`, `e: "-x"`, and `parse_fm` reads `k: [a, "b, c"]` as `['a', 'b, c']` and `n: ~` as null. No automated test yet.
<!-- file: TC-3.md -->
---
id: TC-3
title: Tool keys and derived refs
verifies: [C6, C7]
---

`SpecItOut/tests/test_pins.py`: "repin within the tier clears that suspect and writes no record" — `pins` changes without a record and `check` still passes. Not yet automated: changing only `order` keeps the hash; a recorded clause citing `R-GEN-002` sets `refs: [R-GEN-002]`. No automated test yet.
<!-- file: prose.md -->
The front matter is a deliberate subset of YAML (ADR-DOCS-1): flat keys, one-line lists, nothing nested. The
tool writes `refs`, `pins`, `hash` and the other tool keys; an author writes the rest.
