---
id: TC-2
title: Refused at the queue, all or nothing
verifies: [C3, C5, C8, C10]
---

`runtime/tests/test_issues_design_gate.py`: two `ready` issues, the second citing a screen without a mockup (it reached `ready` before the pack was named); `issues enqueue 1 2 --action implement --plan` and the same without `--plan` are refused, and the queue file is unchanged; the same call through the HTTP API returns the same error.
