---
id: R-PLUG-020
title: Delegation modes and model lookup
status: active
version: 0.3.0
rev: 1
page: PLUG.1
slot: reqs
order: 20
source: [F-PLUG-5, SRC-19]
constrained_by: [A-PLUG-5]
reverse_engineered: true
hash: 8e51d9f1f78f
---

C1: The delegation runner MUST know the functions `research`, `test-analysis`, `peer-review`, `summarize`, `triage`, `commit-message`, `changelog`, `docs-page`, `test-scaffold`, `review-lint`, `vault-capture`, `translate` and `health-scan`, each with the agent that does it as a subagent and the access an external delegate gets (`read+web` for `research`, `read` otherwise).
C2: The delegation runner MUST take a function's delegate from `delegation.<function>` in `~/.claude/specitout.json`, else, when the key is absent, from its default (C7): none or null is `session`; harness `claude` without `"mode": "headless"` is `subagent`; anything else is `external`.
C3: `sio-delegate which FUNCTION` MUST print `function`, `how`, `delegate` and `message`, and for a subagent also `agent` and `model`.
C4: `sio-delegate list` MUST print, for every function, `does`, `delegate` and `how`.
C5: `sio-delegate model AGENT` MUST print `agent`, `model` and `source`: `models.<agent>` of the configuration with source `config`, else the `model:` of the plugin's `agents/<agent>.md` with source `agent default`, else model null.
C6: `sio-delegate run` for a function that is not external MUST print what to do instead and exit 0 without running anything; an unknown harness MUST exit 2 with `unknown harness <name>; use claude, qwen or opencode`.
C7: The delegation runner MUST default, with harness `claude`, `summarize` and `commit-message` to model `haiku`, and `docs-page`, `test-scaffold` and `review-lint` to model `sonnet`; every other function MUST have no default, and a configured null MUST turn a default off.
C8: `sio-delegate which` and `sio-delegate list` MUST print `source`: `config` when `delegation` names the function (null included), `default` when C7 applies, else null.
