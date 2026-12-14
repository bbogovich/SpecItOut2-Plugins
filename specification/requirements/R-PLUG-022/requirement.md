---
id: R-PLUG-022
title: Recording and reporting token cost
status: active
version: 0.4.0
rev: 3
page: PLUG.1
slot: reqs
order: 22
source: [F-PLUG-6, SRC-19]
constrained_by: [A-PLUG-6, M-PLUG-5]
reverse_engineered: true
hash: 6763925fea05
---

C1: `sio-cost mark TASK [--issue N] [--requirements R,…]` MUST only print `mark`, `issue`, `requirements` and `ts`; the cost recorder finds the mark later in the transcript.
C2: `sio-cost record` MUST read the transcript named by `--transcript`, else the file of the session named by `CLAUDE_CODE_SESSION_ID` when it exists, else the newest `~/.claude/projects/<folder>/*.jsonl` for the working directory or the nearest parent that has one (the folder name being the path with every non-alphanumeric character as `-`), together with its `<session>/subagents/agent-*.jsonl`.
C3: Without a transcript, `sio-cost record` MUST print `{"error": "no session transcript found; pass --transcript PATH"}` and exit 1.
C4: The cost recorder MUST count each request's usage once, keeping the entry with the most output tokens for a repeated request ID.
C5: `sio-cost record` MUST find the transcript it was called from, the session's or a subagent's, as the one whose `record` command has no result yet (the newest such command). Inside Claude Code (`CLAUDECODE` set) and without `--transcript`, when no such command is found it MUST read the transcripts again for up to ten seconds, and then exit 1 recording nothing, saying to run it again; otherwise it MUST take the session's transcript.
C6: `sio-cost record` MUST append one record per agent, task and model to `ledger.costs` of `.specitout/docs.json` (relative to the project root), else `.specitout/costs.jsonl`, unless `--dry-run` is given.
C7: When `pricing.<model>` is configured (dollars per million tokens per token kind; a key ending in `*` matches a model prefix), the record MUST carry `usd` rounded to four decimals.
C8: `--comment` with `--issue` MUST post the task table as a comment on the issue through the plugin's `bin/sio issues comment` (`bin/vio` in VibeItOut).
C9: `sio-cost session [--transcript PATH]` MUST print the session's totals per model and write nothing.
C10: `sio-cost report [--by requirement|issue|task|model|agent]` (default `requirement`) MUST total tokens and `usd` per key, divide a record shared by several requirements equally among them, and sort by total tokens, largest first; `--page` MUST write `index.md` beside the costs file, marked as generated.
C11: A record called from a subagent MUST cover that subagent's own events since the later of its previous successful record and the session's previous successful record, split at the marks in its own transcript.
C12: A record called from the session MUST cover, since the session's previous successful record, the session's own events, split at its marks, and each subagent's events that no successful record of that subagent covers, under the session's task at their time.
C13: A `record` command whose result is an error, or that has `--dry-run` or `--help`, MUST NOT count as a previous record.
C14: Each record MUST carry `agent`: `main`, or the `agentType` of the subagent's `agent-<id>.meta.json` (`unknown` without one).
C15: `sio-cost report --by agent` MUST total a record without `agent` under `(none)`.
C16: The cost recorder MUST take `sio-cost mark` and `sio-cost record` from a transcript only where the command stands at the start of a simple command (after the start, a newline, `;`, `&&`, `||`, `|` or `(`, with variable assignments and a folder before its name allowed), not where another command mentions it.
