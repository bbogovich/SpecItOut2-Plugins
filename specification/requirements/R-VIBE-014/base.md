---
id: R-VIBE-014
title: "Health: code signals"
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 14
source: [F-VIBE-6]
constrained_by: [ADR-VIBE-3]
reverse_engineered: true
hash: f5729284f25d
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
<!-- file: TC-1.md -->
---
id: TC-1
title: Duplication and TODOs
verifies: [C5, C6, C9]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_09_health` — two files sharing an eight-line block give `duplicate_blocks` ≥ 2, a TODO and a FIXME give `todo` 2, and `status` is green, amber or red.
<!-- file: TC-2.md -->
---
id: TC-2
title: Thresholds turn red; per-glob limits
verifies: [C4, C5, C9]
---

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10_health_thresholds_from_manifest` — `dup_amber: 1, dup_red: 2` give `red` with "duplicated blocks" in `advice`; `large_file_lines: 5, large_red: 1` list `src/acme/a.py` in `large_files`; `large_file_limits: {"src/acme/*.py": 100}` removes it.
<!-- file: TC-3.md -->
---
id: TC-3
title: File reading, tests, churn and ratio
verifies: [C1, C2, C3, C7, C8]
---

A binary `.py` file and a 3 MB `.js` file are not counted; `tests/test_x.py` counts under `tests.files`; a file in 6 of the last 10 commits is in `churn_hot`; five source files and one test file give the "few test files" advice; `--run-tests` with a failing command gives `red` and "tests fail". No automated test yet.
<!-- file: prose.md -->
The signals are cheap, deterministic and language-neutral: they read only git history and file text,
so they work for any prototype. Only these code signals can turn health red (ADR-VIBE-3).
