---
id: R-VAULT-025.CR-3
target: R-VAULT-025
kind: correction
version: 0.11.2
date: 2026-12-28
issue: "#39"
summary: "as built (#39): search --hybrid leaves handoff questions to recency; absent_not_captured reads the query-log database, counts and limits; tests named"
from: 0d54521d5e76
to: d7ac24727555
---

## Clauses

@ C1 replace
- `sio-vault curation [--days N] [--limit N]` MUST read the `query` events of the daily logs in the window (default 7 days) and the index, and write nothing.
+ `sio-vault curation [--days N] [--limit N]` MUST read the `query` events of the daily logs in the window (default 7 days), the query-log database (for C9) and the index, and write nothing.
@ C9 edit
~ The report MUST add `absent_not_captured`: the queries [-reported-]{+in the window whose latest report is+} `--absent`{+ and+} that no capture in the same session followed within 120 minutes, {+newest first, at most `--limit`, +}each with its query id, text and [-session.-]{+session; and `absent_not_captured_queries`, their number before the limit. It MUST leave out the actors C4 and C8 leave out, under the same flags.+}

## Files

```diff
--- a/TC-4.md
+++ b/TC-4.md
@@ -10,3 +10,5 @@
 
-C9: to be written by #39 in `runtime/tests/`: a query reported `--absent` with no capture after it is listed in
-`absent_not_captured`, one followed by a capture in the same session within 120 minutes is not.
+C9: `runtime/tests/test_vault_capture_checks.py` `AbsentNotCapturedTests`: an absence with no capture after it is listed with its id, text and session; a
+capture in the same session within 120 minutes answers it, and one in another session, before the query or after
+the window does not; only the latest report counts; test and compare actors are listed only with their flags;
+`--limit` cuts the list, not the count; a missing query log gives an empty list and is not created.
--- a/prose.md
+++ b/prose.md
@@ -8 +8,6 @@
 Backend-comparison runs replay the same queries many times: on 2026-12-14 one such run was 533 of the 936 query events curation counted, and filled its zero-result and any-term lists. Left out by default, they no longer pass for real traffic (#34). An absence report that no capture followed is a finding the vault still lacks (#39).
+
+As built (#39). Feedback, sessions and captures are in the query-log database (R-VAULT-024), not in the daily logs,
+so C9 reads it, read-only; a missing database gives an empty list and is not created. Any capture in the session
+within the window answers the absence, whatever its title; the `correct_absence` figure of `feedback stats` asks
+for a shared word instead. A query logged without a session cannot be tied to a capture and is listed.
```
