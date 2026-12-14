---
id: F-VIBE-6
title: Health signals and audits
status: active
version: 0.2.0
rev: 0
page: FEAT.VIBE
slot: features
order: 6
source: [SRC-14, SRC-16, SRC-18]
reverse_engineered: true
hash: 78731ada4025
---

G1: A rapidly built prototype decays; the developer needs objective signals of when to clean up, and agents that clean up without changing behaviour.
C1: `vio health` reports deterministic, language-neutral signals from git and the files: issues since the last audit and refactor, churn hot spots, large files, duplicated blocks, TODO markers, the test-file ratio, suspect citations, unstable items, requirements without test cases and files no `Spec-Ref` commit touched.
C2: It rates the prototype green, amber or red with advice; only code signals can make it red.
C3: Its thresholds are configurable in the manifest, including larger line limits for files that are large by nature.
C4: The vibe-audit skill runs the definition, design (with a design tier), specification, code and site auditors in parallel; they bring the documents in line with the code and file behaviour-preserving refactor issues.
C5: `vio health --mark-audit` records an audit, restarting the count of issues since the last one.
AC1: Two source files sharing an eight-line block give `duplicate_blocks` of at least 2; one TODO and one FIXME give `todo` 2.
AC2: With `dup_amber: 1` and `dup_red: 2` in `health.thresholds`, the status is red and the advice names duplicated blocks.
AC3: A file over `large_file_lines` is listed in `large_files` unless a `large_file_limits` glob matching it allows more lines.
AC4: After `vio health --mark-audit`, `since_audit` is 0.
AC5: The code-auditor edits no file; its output is refactor issues.
<!-- file: prose.md -->
**Problem.** Fast prototyping piles up duplication, large files and documents that lag the code. Without a
measure, cleanup happens too late or never.

**Change.** `vio health` gives a cheap, repeatable reading from git and the files. An audit every ten issues
(by default), or when health turns amber or red, runs five auditors: four correct documents to the code, and
the code auditor files refactors for the queue. Document signals are information only (ADR-VIBE-3).

Migrated from F-LIFE-3 of the earlier definition (SRC-18), checked against the code.
