---
id: R-PLUG-020
title: Delegation modes and model lookup
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 20
source: [F-PLUG-5]
constrained_by: [A-PLUG-5]
reverse_engineered: true
hash: 4081ea80235d
---

C1: The delegation runner MUST know the functions `research`, `test-analysis`, `peer-review`, `summarize`, `triage`, `commit-message`, `changelog`, `docs-page`, `test-scaffold`, `review-lint`, `vault-capture`, `translate` and `health-scan`, each with the agent that does it as a subagent and the access an external delegate gets (`read+web` for `research`, `read` otherwise).
C2: The delegation runner MUST take a function's delegate from `delegation.<function>` in `~/.claude/specitout.json`: none or null is `session`; harness `claude` without `"mode": "headless"` is `subagent`; anything else is `external`.
C3: `sio-delegate which FUNCTION` MUST print `function`, `how`, `delegate` and `message`, and for a subagent also `agent` and `model`.
C4: `sio-delegate list` MUST print, for every function, `does`, `delegate` and `how`.
C5: `sio-delegate model AGENT` MUST print `agent`, `model` and `source`: `models.<agent>` of the configuration with source `config`, else the `model:` of the plugin's `agents/<agent>.md` with source `agent default`, else model null.
C6: `sio-delegate run` for a function that is not external MUST print what to do instead and exit 0 without running anything; an unknown harness MUST exit 2 with `unknown harness <name>; use claude, qwen or opencode`.
<!-- file: TC-1.md -->
---
id: TC-1
title: Modes and models
verifies: [C2, C3, C5]
---

`SpecItOut/tests/test_delegate.py`: "unset function runs in the session", "claude harness means a subagent on
the model", "config overrides an agent's model".
<!-- file: TC-2.md -->
---
id: TC-2
title: Function table and run refusals
verifies: [C1, C4, C6]
---

Check: `sio-delegate list` prints the thirteen functions; `sio-delegate run triage --prompt-file p.md` with
triage unset prints `"how": "session"` and exits 0; with `{"harness": "x"}` it exits 2 with the message. No
automated test yet.
<!-- file: prose.md -->
The default models are set per agent in each plugin's `src/agents/registry.json` (opus for authoring and
review, sonnet for implementation and queue work, haiku for extraction); policy `delegation` explains when to
ask.
