---
id: M-PLUG-5
title: Cost record
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: entities
order: 5
reverse_engineered: true
hash: 43038d68fde5
---

F1: date: string — `YYYY-MM-DD`
F2: session: string — the transcript's session ID
F3: harness: string — `claude` by default
F4: issue: string or null
F5: requirements: list of R-IDs
F6: task: string — a marked task, `unmarked`, or `delegate:<function>`
F7: model: string
F8: tokens: object — `input`, `output`, `cache_read`, `cache_write`, `requests` (and `subagent_requests` from `record`)
F9: usd: number — only when a price is configured
F10: seconds, tokens_known — on delegation records
I1: Each line of the costs file MUST be one JSON object; lines are only appended.
<!-- file: prose.md -->
One line of `costs.jsonl` per task and model, written by `sio-cost record` and by the delegation runner.
