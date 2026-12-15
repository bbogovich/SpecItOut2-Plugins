---
id: F-VIBE-6
title: Health signals and audits
status: active
version: 0.6.0
rev: 3
page: FEAT.VIBE
slot: features
order: 6
source: [SRC-14, SRC-16, SRC-18, SRC-21, SRC-22, SRC-23]
reverse_engineered: true
hash: 19f9902a0992
---

G1: A rapidly built prototype decays; the developer needs objective signals of when to clean up, and agents that clean up without changing behaviour.
C1: `vio health` reports deterministic, language-neutral signals from git and the files: issues since the last audit and refactor, churn hot spots, large files, duplicated blocks, TODO markers, the test-file ratio, suspect citations, unstable items, requirements without test cases and files no `Spec-Ref` commit touched.
C2: It rates the prototype green, amber or red with advice; only code signals can make it red.
C3: Its thresholds are configurable in the manifest, including larger line limits for files that are large by nature and files left out of the duplicate count because they are copies kept on purpose.
C4: The vibe-audit skill runs the definition, design (with a design tier), specification, code and site auditors under one audit issue, those that commit one after another; they bring the documents in line with the code and file behaviour-preserving refactor issues.
C5: `vio health --mark-audit` records an audit, restarting the count of issues since the last one.
C6: `vio health` says whether an audit is due: after the configured number of issues, or when the code signals turned amber or red since the last audit; document signals never make one due.
AC1: Two source files sharing an eight-line block give `duplicate_blocks` of at least 2; one TODO and one FIXME give `todo` 2.
AC2: With `dup_amber: 1` and `dup_red: 2` in `health.thresholds`, the status is red and the advice names duplicated blocks.
AC3: A file over `large_file_lines` is listed in `large_files` unless a `large_file_limits` glob matching it allows more lines.
AC4: After `vio health --mark-audit`, `since_audit` is 0.
AC5: The code-auditor edits no file; its output is refactor issues.
AC6: One suspect citation with green code signals gives `audit_due` false.
AC7: Two source files sharing an eight-line block give `duplicate_blocks` 0 when a `dup_exclude` glob matches one of them, and both files still count for every other signal.
AC8: Two source files that share only a run of import lines give `duplicate_blocks` 0.
