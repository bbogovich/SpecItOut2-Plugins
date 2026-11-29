---
id: R-VAULT-017
title: Links are checked and reciprocated on write
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 17
source: [F-VAULT-5, F-VAULT-6]
constrained_by: [A-VAULT-4]
requires: [R-VAULT-004]
reverse_engineered: true
hash: cf891d0d2cd7
---

C1: `capture`, `memory`, `trouble`, `link` and `edit` MUST refuse, before writing anything, a link whose target names no note in the vault (by path, path suffix or title, with no fuzzy match), with an error naming the target and up to five nearest note names, unless `--allow-dangling` is given.
C2: They MUST refuse, before writing anything, a link whose relation is or degrades to `relates-to` at a weight above 0.5, with an error naming the target and telling the writer to name the relation or lower the weight.
C3: For each link of weight 0.5 or more that a capture writes, or that `link` or `edit` adds or changes, the write path MUST add the inverse relation at the same weight, with the note `see <title>`, to the target's front matter, unless the target is missing or read-only or `--backlink false` is given; a link already present with the same weight and note MUST be left unchanged.
C4: `sio-vault link <note> <target>:<rel>:<weight>[:<note>]…` (also `--link` and `--links-json`) MUST add or strengthen the note's links, set `updated` and re-index the note and the targets that got a backlink; a link of another relation to a target the note already links to MUST be added beside it and the existing relations reported in `existing_rels`.
C5: `link … --replace` MUST first remove every existing link from the note to that target, so the relation changes, and MUST report the removed links in `replaced`.
C6: `sio-vault unlink <note> <target>[:<rel>]…` MUST remove the note's links to each target (only those of the relation, when one is given), set `updated` and re-index the note; it MUST NOT remove the target's reciprocal link, MUST name it in `reciprocals_kept`, and MUST return `changed: false` when the note had no such link.
C7: `edit` MUST judge only the links it adds or changes, so a note that already holds a dangling or strong `relates-to` link stays editable.
