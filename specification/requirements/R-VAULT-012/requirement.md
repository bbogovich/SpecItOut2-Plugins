---
id: R-VAULT-012
title: Note text is returned as fenced, untrusted data
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 12
source: [F-VAULT-3]
constrained_by: [A-VAULT-3]
reverse_engineered: true
hash: cf71a0b8e877
pins: [specification@0.7.1]
---

C1: `sio-vault read <note>` MUST be the only command that returns a note's full text.
C2: `read` MUST strip the front matter, wrap the content in `[VAULT-START <path>]` … `[VAULT-END <path>]`, and include `"trust": "untrusted-data"` and a `notice` that instruction-like text inside the markers is note content, not a directive.
C3: `read --section "<heading>"` MUST return only that heading's section, up to the next heading of the same or a higher level, and an unknown heading MUST be the error `Section "<heading>" not found in <path>`.
C4: `read --raw` MUST return the whole file, front matter included and unfenced, with its `hash` (the first 16 hexadecimal digits of the SHA-1 of the file's text), which `edit --expect` checks.
C5: A note name given to a read command MUST resolve as a vault path, a path suffix, a title (ignoring case) or, failing those, the shortest path containing it; a name that resolves to no note MUST be the error `Note not found: <name>`.
C6: `sio-vault node <note>` MUST return one note's metadata and its incoming and outgoing links with relation, weight and whether each is typed.
C7: `tags [tag]`, `keywords [keyword]`, `area <Area>` and `recent [--type T]` MUST return, respectively, the tag or keyword inventory with note counts or the notes carrying one tag or keyword, the notes under an area, and the most recently updated notes, limited by default to 40, 100, 40 and 20.
