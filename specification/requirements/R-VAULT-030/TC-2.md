---
id: TC-2
title: Evaluation harness
verifies: [C5, C6]
---

The harness is run by hand, as `runtime/eval/README.md` describes; `runtime/eval/run_eval.py` sets
`VG_LOG_ENABLED=0` for itself and for each method's subprocess. No automated test yet.
