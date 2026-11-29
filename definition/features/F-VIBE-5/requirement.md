---
id: F-VIBE-5
title: Linked documentation and code commits
status: active
version: 0.2.0
rev: 0
page: FEAT.VIBE
slot: features
order: 5
source: [SRC-14, SRC-7]
reverse_engineered: true
hash: c4fd39a801a8
---

G1: An issue's code and documents must land together and trace to the issue, from two worktrees that other sessions may be using at the same time.
C1: `vio commit ISSUE --summary S` builds and checks the documents, commits the docs worktree first, then commits the code with trailers linking the issue, the docs commit and the spec refs.
C2: It refuses changed code with no changed document unless a reason is given with `--no-doc-change`.
C3: It refuses when the documents fail `vio-docs check`, and when documentation tiers were written under main.
C4: `--code PATH` and `--docs PATH` commit only the named paths; session settings, the cost log and the run state are never committed.
C5: Two sessions never commit at the same time.
AC1: After `vio commit 1 --summary "CSV export"`, the code commit's body contains `Issue: #1` and `Docs: <the docs worktree's HEAD>`, and both worktrees are clean.
AC2: Changed code with no changed document exits 1 with an error containing "no document".
AC3: With `--code src/acme/cli.py`, the code commit holds exactly that file, and other changed files are listed in `left_uncommitted`.
AC4: A failing `vio-docs check` exits 1 and leaves the docs worktree's HEAD unchanged.
