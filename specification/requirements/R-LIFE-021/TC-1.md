---
id: TC-1
title: Config
verifies: [C1, C2, C3, C4, C5]
---

`SpecItOut/tests/test_stages.py`: `config set is a dry run`, `config check reports the missing context block` and `unknown delegation
function refused`. The script is skipped when the example projects are absent (`SPECITOUT_EXAMPLES`). `show` and the invalid-JSON refusal have no automated test yet.
