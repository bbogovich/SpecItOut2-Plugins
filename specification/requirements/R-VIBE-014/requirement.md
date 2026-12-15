---
id: R-VIBE-014
title: "Health: code signals"
status: active
version: 0.7.0
rev: 2
page: VIBE.1
slot: reqs
order: 14
source: [F-VIBE-6, SRC-22, SRC-23]
constrained_by: [ADR-VIBE-3]
reverse_engineered: true
hash: 03876bb674b4
---

C1: `vio health` MUST read as code the files tracked on main whose extension is in its code list (among them `.py`, `.swift`, `.js`, `.ts`, `.c`, `.cpp`, `.cs`, `.java`, `.kt`, `.go`, `.rs`, `.rb`, `.php`, `.sh`, `.css`, `.html`, `.sql`), skipping files over 2,000,000 bytes and files with a NUL byte in their first 8192 bytes.
C2: `vio health` MUST count as test files the code files in a `test`, `tests`, `Tests`, `__tests__`, `spec`, `specs`, `testing` or `androidTest` folder or named `test_*`, `*_test.*`, `*.test.*`, `*.spec.*`, `*Test.*` or `*Tests.*`, and the other code files as source files.
C3: A churn hot spot MUST be a code file touched by at least max(`churn_hot_min`, ⌈commits × `churn_hot_share`⌉) of the last `churn_window` commits on main; any hot spot MUST be amber.
C4: A file MUST be large when its line count exceeds the largest `large_file_limits` limit whose glob matches it, or else `large_file_lines`; `large_red` or more large files MUST be red, and fewer but at least one amber.
C5: Duplicated blocks MUST be counted among source files as runs of `dup_window` consecutive meaningful lines (whitespace collapsed, at least four characters, a word character) that occur in more than one place, each run counted once per copy; `dup_red` or more MUST be red, and `dup_amber` or more amber.
C6: TODO markers MUST count each `TODO`, `FIXME`, `XXX` and `HACK` word in all code files; `todo_red` or more MUST be red, and `todo_amber` or more amber.
C7: With five or more source files and a test-to-source file ratio below `test_ratio_min`, the status MUST be amber.
C8: With `--run-tests`, a failing test command MUST be red.
C9: The status MUST be `red` when a red signal holds, else `amber` when an amber signal holds, else `green`; `advice` MUST join the signals' texts with `; `, or be "nothing to do".
C10: A source file whose path matches a `dup_exclude` glob, by the same matching as `large_file_limits`, MUST be left out of the duplicate count of C5 and its examples.
C11: A source file matching a `dup_exclude` glob MUST still count for every other signal.
C12: An import line MUST NOT be a meaningful line of C5: a line that, whitespace trimmed, is a one-line `import …`, `from … import …`, `#include …`, `#import …`, `@import …`, `using <name>;` or `use <path>;` statement.
