---
id: R-VAULT-021
title: Moving, deleting, merging and renaming terms
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 21
source: [F-VAULT-6]
constrained_by: [A-VAULT-4]
requires: [R-VAULT-018]
reverse_engineered: true
hash: 212c0857de12
---

C1: `move`, `delete`, `merge`, `relink` and `terms … rename|drop` MUST change nothing without `--apply`, and their dry run MUST return what the apply would change.
C2: `sio-vault move <note> <folder> [--name N]` MUST move or rename the note, rewrite every reference that spells its path (and, for a rename, every reference by its old name), carry its chunk vectors over and re-index the touched notes; it MUST refuse a folder that is not a vault folder, a `--name` holding a path, an existing destination, and a new name that another note already has.
C3: `sio-vault delete <note> [--keep-links]` MUST remove the front-matter links that point at the note, turn body wikilinks to it into plain text (unless `--keep-links`), move the file to `<vault>/.trash/<YYYYMMDD-HHMMSS>/<path>`, drop it from the index and re-index the notes that referred to it.
C4: `sio-vault merge <keep> <absorb>` MUST return both texts and a merged draft as its dry run; with `--apply` and the merged text (`--file PATH|-`) it MUST write that text to `<keep>`, point every reference to `<absorb>` at `<keep>` and trash `<absorb>`; it MUST refuse a note merged into itself and merged text without front matter, and MUST return `error: "changed"` when a note's hash differs from `--expect-keep` or `--expect-absorb`.
C5: `sio-vault relink` MUST point each dangling link that spells a path no longer existing at the one note that now has that file name, and MUST list ambiguous, missing and name-only links without changing them.
C6: `sio-vault supersessions` MUST list, writing nothing, every newer/older pair from `supersedes` links, their `superseded-by` inverses and `supersedes:` fields, newest first, with both notes described and whether they can be merged.
C7: `sio-vault inbox [note] [--neighbours] [--limit N]` MUST list the notes of `inboxDir` with suggested folders scored from the folders of the notes they link to and from, from capture's routing and, for one note or with `--neighbours`, from the folders of their nearest notes by meaning; it MUST never suggest the inbox or a read-only area.
C8: `sio-vault terms keyword|tag [list]` MUST list the keyword or tag inventory joined with the declarations in `KEYWORDS.md` or `tags.md`; `rename <old> <new>` and `drop <term>` MUST rewrite the front matter of every writable note carrying it (a body `#tag` stays as written and is listed in `inline_only`) and its declaration; `declare <term> --description D [--section S]` and `undeclare <term>` MUST change only the declaration list.
