---
id: R-VIBE-022
title: Verb routing in bin/vio
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 22
source: [F-VIBE-10]
constrained_by: [A-VIBE-2]
reverse_engineered: true
hash: c9994306da7d
---

C1: `bin/vio` MUST follow its own symbolic links to find the plugin root, and run Python through `bin/_py.sh` (`SPECITOUT_PYTHON`, else `python3`).
C2: `bin/vio` MUST send the verbs `run`, `commit`, `health` and `graduate` to `scripts/vibe.py`.
C3: `bin/vio` MUST send `init` to `scripts/vibe.py` when the arguments contain `--layout prototype` or `--layout=prototype`, and to `scripts/lifecycle.py` otherwise.
C4: `bin/vio` MUST send `env`, `context`, `change`, `handoff`, `reconcile` and `source` to `scripts/lifecycle.py`, and `templates` to `scripts/templates.py` without the verb.
C5: `bin/vio` MUST send every other verb, or no verb, to the issue client through `scripts/issues.py`.
