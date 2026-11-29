---
id: M-PLUG-4
title: Delegation run folder
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: entities
order: 4
reverse_engineered: true
hash: a4c987993d38
---

F1: prompt.md — the task plus the result contract, written by the delegation runner
F2: result.md — written by the delegate: front matter `status` (`done`, `needs-input`, `failed`) and `summary`, then the result
F3: question.md — written by the delegate instead of guessing
F4: answer.md — written by `sio-delegate answer`
F5: status.json — written only by the delegation runner: `state`, `function`, `harness`, `model`, `mode`, `access`, `issue`, `requirements`, `timeout`, `pid`, `session`, `started`, `finished`, `exit`, `tokens`, `error`
F6: log.txt — the harness's standard output and error, appended per execution
E1: state: queued · running · needs-input · done · failed
I1: The folder name MUST be `<YYYYmmdd-HHMMSS>-<function>`, under `.specitout/delegations/`, which is git-ignored.
