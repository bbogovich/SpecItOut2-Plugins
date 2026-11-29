---
id: TC-1
title: Catalogue
verifies: [C1, C2, C3]
---

`SpecItOut/tests/test_templates.py`: `Metadata.test_every_template_json_is_complete_and_consistent` (at least 25 templates, each with its
required keys). `list` and `show` output, and the `show` error with exit 2, have no automated test yet: run
`sio templates show nope` and expect exit 2 with `error` and `templates`.
