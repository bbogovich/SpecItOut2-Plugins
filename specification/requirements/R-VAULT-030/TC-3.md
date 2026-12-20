---
id: TC-3
title: Baseline set and replay
verifies: [C7, C8, C9]
---

To be written by #34 in `runtime/tests/`: on a fixture query log with two useful, one absent and one `agent:compare` query, `make_baseline.py` writes three labelled rows and refuses to overwrite; `replay` on a fixture vault reports top-1 useful, recall@3 and weak precision and recall, and two replays of an unchanged index give identical figures. C9 is checked on each ranking issue (#35–#38) by the replay reports on the issue.
