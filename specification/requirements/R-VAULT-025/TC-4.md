---
id: TC-4
title: Compare actors and absences never captured
verifies: [C8, C9]
---

To be written by #34 and #39 in `runtime/tests/`: a log with one `agent:compare` query and one developer query counts one query and reports one left out, and two with `--include-compare`; a query reported `--absent` with no capture after it is listed in `absent_not_captured`, one followed by a capture in the same session within 120 minutes is not.
