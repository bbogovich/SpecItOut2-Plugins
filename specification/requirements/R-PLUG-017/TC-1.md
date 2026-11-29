---
id: TC-1
title: Refused edits
verifies: [C1, C2, C3, C4]
---

`SpecItOut/tests/test_policy_guard.py`: "generated docs refused", "change history refused", "released item
outside a draft refused", "ledger files are refused". C4's pending exemption: no automated test yet (check:
an item whose `requirement.md` has `version: pending` and `rev: 0` is editable with its policies loaded).
