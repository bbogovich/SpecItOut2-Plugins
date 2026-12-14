---
id: R-PLUG-011
title: Launchers and the sio dispatcher
status: active
version: 0.5.0
rev: 1
page: PLUG.1
slot: reqs
order: 11
source: [F-PLUG-3, SRC-21]
constrained_by: [A-PLUG-3]
reverse_engineered: true
hash: f48b82e39793
---

C1: Each launcher in a plugin's `bin/` MUST resolve its own path through every symbolic link, absolute or relative, and take the plugin root as the parent of the folder that holds it.
C2: The launchers MUST run the interpreter named by `SPECITOUT_PYTHON`, else the `python3` found on the PATH.
C3: When `<plugin root>/lib/specitout` exists, the launchers MUST put `<plugin root>/lib` first on `PYTHONPATH`; otherwise, when `SPECITOUT_SRC` is set, they MUST put it first.
C4: `sio-policy`, `sio-cost`, `sio-delegate` and `sio-docs` MUST run `scripts/policy.py`, `scripts/cost.py`, `scripts/delegate.py` and `lib/sio_docs.py` with all their arguments.
C5: `sio` MUST run `scripts/lifecycle.py` for `env`, `init`, `context`, `change`, `handoff`, `reconcile` and `source`, `scripts/stages.py` for `items`, `correct`, `release`, `coverage`, `plan` and `config` (but `config --set-token …` goes to the client), `scripts/promote.py` for `proto` and `scripts/templates.py` for `templates` (both without the first argument), and `python -m specitout.sio` for anything else.
C6: `sio-opencode` and `sio-vault-opencode` MUST run `python -m specitout.hosts.opencode --plugin <plugin root>` with their arguments.
