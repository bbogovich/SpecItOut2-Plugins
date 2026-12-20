---
id: R-VAULT-025.CR-1
target: R-VAULT-025
kind: revision
version: 0.10.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: 22ede4d0cb8d
to: 12ca9319eea1
---

## Clauses

@ C8 insert after C7
+ The report MUST leave out the events of actors whose name starts with `agent:compare` or `bench` (backend-comparison and benchmark runs), unless `--include-compare` is given, and MUST report how many it left out.
@ C9 insert after C8
+ The report MUST add `absent_not_captured`: the queries reported `--absent` that no capture in the same session followed within 120 minutes, each with its query id, text and session.

## Files

```diff
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,7 @@
+---
+id: TC-4
+title: Compare actors and absences never captured
+verifies: [C8, C9]
+---
+
+To be written by #34 and #39 in `runtime/tests/`: a log with one `agent:compare` query and one developer query counts one query and reports one left out, and two with `--include-compare`; a query reported `--absent` with no capture after it is listed in `absent_not_captured`, one followed by a capture in the same session within 120 minutes is not.
--- a/prose.md
+++ b/prose.md
@@ -6 +6,3 @@
 than `query_feedback` log lines.
+
+Backend-comparison runs replay the same queries many times: on 2026-12-14 one such run was 533 of the 936 query events curation counted, and filled its zero-result and any-term lists. Left out by default, they no longer pass for real traffic (#34). An absence report that no capture followed is a finding the vault still lacks (#39).
```
