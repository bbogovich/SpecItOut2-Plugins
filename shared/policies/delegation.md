# Delegation, model allocation and cost

**Why.** Quotas run out. Spend the frontier model on judgement; give self-contained work to a cheaper model,
another harness, or a script. Deterministic work (checks, diffs, ledgers, renders, cost) is always a script.

**Model allocation.** Every agent declares a default `model:` and `effort:` (table: each plugin's
`src/agents/registry.json`): opus for authoring and reviewing definitions, specifications, architecture and
design, the challenger, issue diagnosis and the prototype planner; sonnet for implementation, testing, research,
audits, queue work and release notes (and issue triage that is not a bug: `issue-reviewer` on sonnet, skill
sdd-review-issues); haiku for extraction and packaging (spec-reader, test-planner,
review-packer, project-initializer, vault-librarian, vault-scribe). The VibeItOut `prototype-implementer` is
routed by policy vibe-queue. Before spawning, run `sio-delegate model <agent>` and pass the answer as the Agent
tool's `model`. Override with an alias (`opus`, `sonnet`, `haiku`, `fable`) in `models` of
`~/.claude/specitout.json` (`sio config set models.<agent> '"sonnet"' --apply`; `null` restores the default).
Escalate one level for an issue the developer marks complex; never put a reviewer below the author it reviews.

**Ad-hoc agents** (general-purpose, or any no plugin defines) inherit the session's model unless you pass one, so always pass `model`: haiku to collect or condense; sonnet for documentation, research, analysis and builds with a clear specification; opus only for design, judgement, reverse engineering and hard debugging, or after a cheaper try failed. Give each one task and end it: a long-lived agent re-reads its whole context on every step.

**Functions** (`delegation` in `~/.claude/specitout.json`, keyed by function; `sio-delegate list`):
`research`, `test-analysis`, `peer-review`, `summarize`, `triage`, `commit-message`, `changelog`, `docs-page`,
`test-scaffold`, `review-lint`, `vault-capture`, `translate`, `health-scan`. An absent key takes the default, a
`general-purpose` subagent: haiku for `summarize` and `commit-message`, sonnet for `docs-page`, `test-scaffold`
and `review-lint`; other functions, the session. `null` turns a default off
(`sio config set delegation.summarize null --apply`). Before doing one, run `sio-delegate which <function>`
(`source`: `config`, `default` or null):
- `session` — do it yourself.
- `subagent` — spawn the named agent with the named model; its report is the result. An agent without the Agent tool does the function itself.
- `external` — another harness or headless Claude: write a self-contained prompt file (the delegate
  sees nothing else), run `sio-delegate run <function> --prompt-file F` in the background, and continue.

**Peer review**, the most valuable delegation: a second model, ideally another family, reviews a change before it
merges and challenges its assumptions. Findings are evidence, not verdicts: the author answers each; human approval is unchanged.

**External results.** A delegate writes only `result.md` (front matter `status: done|needs-input|failed`,
`summary:`) in its run folder `.specitout/delegations/<id>/`. It cannot wait: needing a decision, it writes
`question.md` and stops `needs-input`. The instigator answers within its authority,
else asks the developer, then runs `sio-delegate answer <id> --answer-file F` (`sio-delegate wait <id>` where the
host cannot report a finished background command). Never delegate approvals, wording a person approves, security
decisions, or work no test, check or reviewer will examine. A delegate never edits the project.

**Cost.** A skill that changes documents or code marks its major tasks (`sio-cost mark <task>`) and records at
the end (`sio-cost record --issue <n> --requirements <R-IDs>`); delegated runs record themselves (task
`delegate:<function>`). A subagent records its own tokens, the session's record adds what none covered; each
record names its `agent` (`sio-cost report --by agent`). Tokens are facts; money is an estimate, shown only with
`pricing` configured.
