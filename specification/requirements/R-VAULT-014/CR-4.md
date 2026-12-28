---
id: R-VAULT-014.CR-4
target: R-VAULT-014
kind: revision
version: 0.11.1
date: 2026-12-28
issue: "#38"
summary: level stays 0.397; the baseline calibration reports and changes nothing without --write (#38)
from: b0850481e59f
to: d85878cd3bde
---

## Clauses

@ C12 edit
~ The default weak-match level of snowflake-arctic-embed-m-v1.5 MUST [-be-]{+stay the measured level of C6; `calibrate_thresholds.py --baseline` MUST report+} the level [-that-]{+it+} [-`calibrate_thresholds.py`-]{+would+} [-chooses-]{+choose+} on the baseline set (R-VAULT-030.C7), with `absent` as the positive label, and [-the level and -]its precision and [-recall-]{+recall, and+} MUST [-be-]{+change+} [-recorded-]{+nothing+} [-in-]{+without+} [-the requirement's prose.-]{+`--write`.+}

## Files

```diff
--- a/prose.md
+++ b/prose.md
@@ -29,2 +29,3 @@
 lowers recall@3 (0.630 → 0.613) and the replayed weak-flag recall (0.036 → 0.021), so the default was not
-changed in #38; the question went to the developer on #38.
+changed. The developer decided on #38 (2026-12-28) to keep 0.397: best similarity is not a usable absence
+signal on this set, and another signal is a separate issue.
```
