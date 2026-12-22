---
id: R-VAULT-025.CR-2
target: R-VAULT-025
kind: correction
version: 0.10.4
date: 2026-12-21
issue: "#34"
summary: "as built (#34): baseline set and replay options, defaults and figures; project scope as a list; compare-actor and project-scope tests named; A-VAULT-6 provides the replay"
from: 12ca9319eea1
to: 0d54521d5e76
---

## Clauses

(none)

## Files

```diff
--- a/TC-4.md
+++ b/TC-4.md
@@ -6,2 +6,7 @@
 
-To be written by #34 and #39 in `runtime/tests/`: a log with one `agent:compare` query and one developer query counts one query and reports one left out, and two with `--include-compare`; a query reported `--absent` with no capture after it is listed in `absent_not_captured`, one followed by a capture in the same session within 120 minutes is not.
+C8: `runtime/tests/test_vault_baseline.py` `CompareActorCurationTests.test_compare_and_bench_actors_are_left_out_unless_asked_for`:
+a log with one developer, one `agent:compare` and one `bench:…` query counts one query and reports
+`compare_excluded: 2`, and three with `--include-compare`.
+
+C9: to be written by #39 in `runtime/tests/`: a query reported `--absent` with no capture after it is listed in
+`absent_not_captured`, one followed by a capture in the same session within 120 minutes is not.
```
