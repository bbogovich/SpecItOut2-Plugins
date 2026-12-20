---
id: F-VAULT-5
title: Capture that checks before it writes
status: active
version: 0.2.0
rev: 0
page: FEAT.VAULT
slot: features
order: 5
source: [SRC-13, SRC-17, SRC-18]
reverse_engineered: true
hash: a7503caa554a
---

G1: Findings must be recorded mid-task in a form the next query finds, without near-duplicates, dangling links or a contradicting note beside a wrong one.
C1: `sio-vault capture`, `memory` (a decision with why and how to apply) and `trouble` (symptom, root cause, fix, prevention) write a note with full front matter and index it before returning.
C2: `sio-vault log` appends a timestamped entry to today's daily note.
C3: A link to a note that does not exist, a strong `relates-to` link and a flag the write command does not define are refused before anything is written.
C4: A strong link (weight 0.5 or more) writes the inverse link into the target note.
C5: A new note that is a near-copy of an existing one is refused, and a close one is named, so the agent updates, links or supersedes instead.
C6: `--supersedes <old>` marks the old note `superseded`, so retrieval stops returning it.
C7: Read-only areas are never written.
C8: A capture without keywords is warned about, and its project is taken from the working directory when not given.
AC1: Immediately after a capture, `sio-vault search` on a distinctive word of it returns the note.
AC2: `sio-vault memory "D" --link "nosuchnote:explains:0.8"` exits 2 and writes nothing.
AC3: A capture into a read-only prefix exits 2 and creates no file.
AC4: Capturing a restatement of an existing note is refused with that note's path unless `--allow-similar` is given.
A1: F-VAULT-6 (repairs after capture); F-VAULT-7 (project inference).
<!-- file: prose.md -->
**Problem.** Capture used to write whatever it was given: a mistyped link target, an untyped strong link, a
silently ignored `--keyword` flag or a second note restating the first all made the vault worse.

**Change.** Every write passes the same checks before it touches a file, and indexes what it wrote before it
returns, so the next query already sees it.

Migrated from F-KNOW-11 of the earlier definition (SRC-18): the duplicate check at capture (as built, by
embedding similarity) and provenance through `--source` and `--confidence`. Its content-hash refusal of exact
duplicates and the `derived_from` field are not built.
