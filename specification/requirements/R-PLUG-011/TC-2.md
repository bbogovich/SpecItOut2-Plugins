---
id: TC-2
title: sio dispatch
verifies: [C5]
---

Check: `sio env` answers from `scripts/lifecycle.py`, `sio templates list` from `scripts/templates.py`, and
`sio issues list` returns the client's JSON. Indirectly exercised by `SpecItOut/tests/test_stages.py` and
`test_templates.py`; no test names the dispatch table.
