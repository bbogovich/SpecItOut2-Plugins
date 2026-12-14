# Delegation, model allocation and cost

**Why.** Session and weekly quotas run out. Spend the frontier model on judgement; give self-contained work to
a cheaper model, another harness, or a script. Deterministic work (checks, diffs, orders, ledgers, renders,
cost) is always a script — never a prompt.

**Model allocation.** Every agent declares a default model (`model:` in its definition): opus for authoring and
reviewing definitions, specifications, architecture and design, for the challenger and for issue diagnosis;
sonnet for implementation, testing, research, queue work, release notes, curation and setup; haiku for pure
extraction (spec-reader, vault-librarian, vault-scribe). Before spawning an agent, ask
`sio-delegate model <agent>` and pass the answer as the Agent tool's `model` (an alias: opus, sonnet, haiku);
the developer overrides per agent in `models` in `~/.claude/specitout.json`
(`sio config set models.<agent> '"sonnet"' --apply`; `null` restores the default), which is how model
combinations are tried: change the overrides, run the work, compare with `sio-cost report --by model`. Escalate one level for an issue the
developer marks complex; never downgrade a reviewer below the author it reviews.

**Functions** (`delegation` in `~/.claude/specitout.json`, keyed by function; `sio-delegate list`):
`research`, `test-analysis`, `peer-review`, `summarize`, `triage`, `commit-message`, `changelog`, `docs-page`,
`test-scaffold`, `review-lint`, `vault-capture`, `translate`, `health-scan`. Before doing one, run
`sio-delegate which <function>`:
- `session` — do it yourself.
- `subagent` — spawn the named agent with the named model; its report is the result.
- `external` — another harness (Qwen Code, OpenCode, a local model) or headless Claude: write a self-contained
  prompt file (everything the delegate needs; it sees nothing else), run `sio-delegate run <function>
  --prompt-file F` as a background command, and continue other work until it finishes.

**Peer review** is the most valuable delegation: a second model, ideally a different model family, reviews a
change before it merges and challenges the assumptions behind it. Its findings are evidence, not verdicts: the
author answers each one, and the human approval gate is unchanged.

**External results.** A delegate writes `result.md` (front matter `status: done|needs-input|failed`,
`summary:`) in its run folder `.specitout/delegations/<id>/`, and nothing else. It runs non-interactively: it
cannot wait for input, so when it needs a decision it writes `question.md` and stops with `needs-input`. The
instigator answers within its own authority, otherwise asks the developer, then runs
`sio-delegate answer <id> --answer-file F`. Use `sio-delegate wait <id>` where the host cannot report a
finished background command. Never delegate approvals, wording a person approves, security decisions, or work
whose output no test, check or reviewer will examine. A delegate never edits the project; the instigator acts.

**Cost.** Every skill that changes documents or code marks its major tasks (`sio-cost mark <task>`) and records
at the end (`sio-cost record --issue <n> --requirements <R-IDs>`); delegated runs record themselves (task
`delegate:<function>`). A subagent records its own tokens and the session's record adds what no subagent
record covered; each record names its `agent`, and `sio-cost report --by agent` totals them. Tokens are facts;
money is an estimate shown only when `pricing` is configured.
