---
id: R-PLUG-011
title: Launchers and the sio dispatcher
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 11
source: [F-PLUG-3]
constrained_by: [A-PLUG-3]
reverse_engineered: true
hash: b04109302e4b
---

C1: Each launcher in a plugin's `bin/` MUST resolve its own path through every symbolic link, absolute or relative, and take the plugin root as the parent of the folder that holds it.
C2: The launchers MUST run the interpreter named by `SPECITOUT_PYTHON`, else the `python3` found on the PATH.
C3: When `<plugin root>/lib/specitout` exists, the launchers MUST put `<plugin root>/lib` first on `PYTHONPATH`; otherwise, when `SPECITOUT_SRC` is set, they MUST put it first.
C4: `sio-policy`, `sio-cost`, `sio-delegate` and `sio-docs` MUST run `scripts/policy.py`, `scripts/cost.py`, `scripts/delegate.py` and `lib/sio_docs.py` with all their arguments.
C5: `sio` MUST run `scripts/lifecycle.py` for `env`, `init`, `context`, `change`, `handoff`, `reconcile` and `source`, `scripts/stages.py` for `items`, `correct`, `release`, `coverage`, `plan` and `config`, `scripts/promote.py` for `proto` and `scripts/templates.py` for `templates` (both without the first argument), and `python -m specitout.sio` for anything else.
C6: `sio-opencode` and `sio-vault-opencode` MUST run `python -m specitout.hosts.opencode --plugin <plugin root>` with their arguments.
<!-- file: TC-1.md -->
---
id: TC-1
title: Launchers through a symbolic link
verifies: [C1, C2, C3, C4, C6]
---

`SpecItOut/tests/test_launchers.py`, part 1: every executable in each staged plugin's `bin/` (specitout,
vibeitout, sio-vault), linked from an unrelated directory and run with `--help`, prints no `_py.sh` or "No
such file" error ("<plugin>/bin/<name> runs through a symlink").
<!-- file: TC-2.md -->
---
id: TC-2
title: sio dispatch
verifies: [C5]
---

Check: `sio env` answers from `scripts/lifecycle.py`, `sio templates list` from `scripts/templates.py`, and
`sio issues list` returns the client's JSON. Indirectly exercised by `SpecItOut/tests/test_stages.py` and
`test_templates.py`; no test names the dispatch table.
<!-- file: prose.md -->
Every launcher is a POSIX shell script that sources `bin/_py.sh`. Because `sio config` goes to
`scripts/stages.py`, the client's own `config` group (R-PLUG-014.C4) is reached through `python -m
specitout.sio config` only.
