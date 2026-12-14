---
id: M-PLUG-5
title: Cost record
status: active
version: 0.3.0
rev: 1
page: ARCH.PLUG
slot: entities
order: 5
reverse_engineered: true
hash: a2b2e50a7ada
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
F11: agent: string — the agent type that spent the tokens, `main` for the session itself; absent in records written before version 0.3.0 and on delegation records
I1: Each line of the costs file MUST be one JSON object; lines are only appended.
