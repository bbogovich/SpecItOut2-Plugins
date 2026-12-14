---
id: TC-2
title: Record and report from a transcript
verifies: [C1, C2, C3, C4, C5, C7, C8, C9, C10]
---

Check with a scratch transcript holding two assistant messages with the same `requestId` (output 5 and 9), a
Bash `sio-cost mark build` between two usage events, and a final `sio-cost record`: `sio-cost record
--transcript t.jsonl --dry-run` prints tasks `unmarked` and `build`, the repeated request counted once with
output 9; with `pricing` `{"claude-*": {"input": 3}}` each row has `usd`; `sio-cost report --by model` sorts
largest first; `--page` writes `index.md`. Without a transcript, `record` exits 1; with `CLAUDE_CODE_SESSION_ID` set to the older of two session files in the project's
folder, the session is that one, and without it the newest. Automated in `SpecItOut/tests/test_cost.py`.
