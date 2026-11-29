---
id: M-VAULT-1
title: Note
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: entities
order: 1
reverse_engineered: true
hash: fec942e5c277
---

F1: path: string · key — vault-relative path; the identity of the note
F2: title: string — `title`, else the file name without `.md`
F3: type: NoteType — one of the eleven note types; anything else is stored empty
F4: area: string — the first folder of the path; empty at the vault root
F5: projects: list of slug — from `projects:`, the legacy `project:` or the folder; `project` holds the first
F6: status: enum(active|draft|superseded|wrong) — default active; an unknown value becomes active
F7: confidence: Confidence — default derived (M-VAULT-3)
F8: source: string · optional — where the fact came from
F9: tags, keywords: list of string — lower-cased; keywords include the tags `KEYWORDS.md` declares
F10: summary: string — the first line of the body that is not a heading, quote, rule or wikilink, at most 220 characters
F11: word_count: integer
F12: created: string · optional — the front-matter date
F13: updated_at: timestamp — the file's modification time
F14: content_hash: string — the first 16 hexadecimal digits of the SHA-1 of the file
R1: links: → M-VAULT-2 (0..*) — typed links from front matter and untyped body wikilinks
R2: chunks: → M-VAULT-4 (0..*) — none for a hub
I1: `path` MUST be unique in the index.
I2: The front-matter `updated` is not indexed; ranking uses the file's modification time.
I3: An invalid field value MUST fall back to its default rather than fail the index.
