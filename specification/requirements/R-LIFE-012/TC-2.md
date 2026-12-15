---
id: TC-2
title: The gate of the tier that changes
verifies: [C2, C3]
---

With `review: {preset: standard, specify: auto}`, an unapproved definition change is refused and a specification change applies; with `full-automatic` and `define: required`, the definition change is refused; a change holding both is refused.

`SpecItOut/tests/test_change_gate.py` — checks the policy taken per tier and for a mixed change, and that `sio change apply` refuses an unapproved definition change under `specify: auto` with `#<n> is not approved`.
