---
id: M-VAULT-2
title: Link
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: entities
order: 2
reverse_engineered: true
hash: 5359efd0dcc3
---

F1: src_path: path · key — the note the link is written in
F2: dst_path: path · key — resolved from a note name, a path or a wikilink (R-VAULT-004)
F3: rel: Relation · key — closed vocabulary (`sio-vault vocab`); absent → `relates-to`
F4: weight: float — 0–1, clamped; a non-numeric value becomes 0.3
F5: link_text: string — a wikilink's alias
F6: is_embed: boolean — an `![[…]]` embed
F7: annotated: boolean — written in front matter (typed) rather than a body wikilink
F8: note: string · optional — why the link exists
R1: to: → M-VAULT-1 (0..1) — the target note; none for a dangling link
I1: A relation outside the vocabulary MUST be stored as `relates-to`.
I2: A link written by a capture, `link` or `edit` with weight 0.5 or more MUST have its inverse written into the target's front matter.
I3: A dangling link MUST be kept, recorded as a `dangling-link` issue.
