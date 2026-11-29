---
id: F-VIBE-4
title: Run the build queue under play, pause and stop
status: active
version: 0.2.0
rev: 0
page: FEAT.VIBE
slot: features
order: 4
source: [SRC-14, SRC-15, SRC-18]
requires: [F-VIBE-3]
reverse_engineered: true
hash: d1b8e324a4cc
---

G1: Queued work must be built one issue at a time under the developer's control, and an interrupted session must lose nothing.
C1: `vio run play`, `vio run pause` and `vio run stop` start the run, let the current issue finish and then stop, or stop at once; the state outlives the session in `.specitout/run.json`, which is never committed.
C2: `vio run next` names the next issue whose dependencies are done, or why there is none (paused, stopped, empty, blocked).
C3: The vibe-run skill gives each issue to a fresh prototype-implementer, which builds it tests first, corrects the documents as built, updates the implementation site and ledger, and commits with `vio commit`.
C4: A stop while an issue is held leaves the run interrupted; the next play resumes the same run and says to recover that issue first.
C5: A failed issue stays failed, the issues that depend on it wait, and independent issues continue.
C6: A frozen prototype never plays.
AC1: With issue 2 depending on issue 1 and both queued, `vio run next` after `vio run play` returns issue 1.
AC2: `pause` while playing gives `pausing`; `stop` while issue 1 is started gives `interrupted`; the next `play` returns `resume_first: true` and the same run id.
AC3: `.specitout/run.json` exists after `play` and never appears in `git status`.
AC4: Across a stop and a later play, the queue entries and the run id are unchanged, so no work is lost or repeated.
