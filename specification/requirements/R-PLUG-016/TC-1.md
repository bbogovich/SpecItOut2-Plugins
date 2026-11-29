---
id: TC-1
title: Commands through the hooks
verifies: [C1, C2, C3, C4, C7]
---

`SpecItOut/tests/test_policy_guard.py`: "governed command denied until its policy loads", "allowed once
loaded", "repeated need refused (no second copy in context)", "a subagent does not inherit the parent's
policies", "ungoverned command passes", "dependency install needs the dependencies policy", "outside a
SpecItOut project the guard is silent".
