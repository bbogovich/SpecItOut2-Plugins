---
id: TC-2
title: Model aliases
verifies: [C3, C4]
---

`SpecItOut/tests/test_delegate.py`: `config set models.implementer` refuses `"inherit"` and `"claude-opus-5-5"` and accepts
`"opus"` and `null` (dry run); `config check` reports a configured full model id.
