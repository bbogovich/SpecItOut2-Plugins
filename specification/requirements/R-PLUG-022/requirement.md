---
id: R-PLUG-022
title: Recording and reporting token cost
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 22
source: [F-PLUG-6]
constrained_by: [A-PLUG-6, M-PLUG-5]
reverse_engineered: true
hash: caf5bb0b2558
---

C1: `sio-cost mark TASK [--issue N] [--requirements R,…]` MUST only print `mark`, `issue`, `requirements` and `ts`; the cost recorder finds the mark later in the transcript.
C2: `sio-cost record` MUST read the transcript named by `--transcript`, else the newest `~/.claude/projects/<folder>/*.jsonl` for the working directory or the nearest parent that has one (the folder name being the path with every non-alphanumeric character as `-`), together with its `<session>/subagents/agent-*.jsonl`.
C3: Without a transcript, `sio-cost record` MUST print `{"error": "no session transcript found; pass --transcript PATH"}` and exit 1.
C4: The cost recorder MUST count each request's usage once, keeping the entry with the most output tokens for a repeated request ID.
C5: `sio-cost record` MUST cover the events since the previous `sio-cost record` command of the main transcript, split at each `sio-cost mark <task>` into tasks, the part before the first mark being `unmarked`.
C6: `sio-cost record` MUST append one record per task and model to `ledger.costs` of `.specitout/docs.json` (relative to the project root), else `.specitout/costs.jsonl`, unless `--dry-run` is given.
C7: When `pricing.<model>` is configured (dollars per million tokens per token kind; a key ending in `*` matches a model prefix), the record MUST carry `usd` rounded to four decimals.
C8: `--comment` with `--issue` MUST post the task table as a comment on the issue through the plugin's `bin/sio issues comment` (`bin/vio` in VibeItOut).
C9: `sio-cost session [--transcript PATH]` MUST print the session's totals per model and write nothing.
C10: `sio-cost report [--by requirement|issue|task|model]` (default `requirement`) MUST total tokens and `usd` per key, divide a record shared by several requirements equally among them, and sort by total tokens, largest first; `--page` MUST write `index.md` beside the costs file, marked as generated.
