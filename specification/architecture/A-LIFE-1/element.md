---
id: A-LIFE-1
title: Lifecycle CLI
status: active
version: 0.7.3
rev: 3
page: ARCH.LIFE
slot: elements
order: 999
level: module
realizes: [F-LIFE-1, F-LIFE-3, F-LIFE-4, F-LIFE-5, F-LIFE-6]
reverse_engineered: true
hash: b78e2ea2bfcd
refs: [A-LIFE-2, A-LIFE-3, A-LIFE-4, M-LIFE-1, M-LIFE-2, M-LIFE-3]
---

P1: provides: `sio env`, `init`, `context`, `change start|record|validate|apply|drafts`, `handoff`, `reconcile` and `source add|ingest`: `shared/scripts/lifecycle.py` is the entry point (the parser, `main` and `context`), `lifecycle_common.py` holds the shared helpers, and `lifecycle_init.py` (init), `lifecycle_change.py` (change, handoff, reconcile, the approval gate) and `lifecycle_sources.py` (source) hold the commands
P2: provides: `find_project`, `env`, `docs` and `run` to the stage steps (A-LIFE-3) and the prototype reader (A-LIFE-4)
P3: provides: every public name of the three modules as `lifecycle.<name>` (`lifecycle.py` star-imports each module and lists only the underscore names `_xlsx` and `_xml_paras` by hand), so the stage steps, `promote.py`, the tests and VibeItOut's init and graduation import or load `lifecycle.py` as before; the layout table `LAYOUTS`, the profile derivation tables and `impl_plan` used by init and its tests
U1: uses A-LIFE-2 — template matching, rendering and merging for the implementation tier
U2: uses the documents tool `sio-docs` (`lib/sio_docs.py`) — new, draft, record, release, build, check, suspects, changes, lens, show
U3: uses the issue client through `bin/sio issues …` — show, create, label, close
D1: data owned: M-LIFE-1 (written at init), M-LIFE-2, M-LIFE-3
K1: The lifecycle CLI MUST use the Python standard library only.
K2: The lifecycle CLI MUST NOT write a tier's history files itself; drafts, records and releases MUST go through `sio-docs`.
K3: Every command MUST print JSON, except `sio context`, which prints plain text.
K4: `lifecycle_common.py` MUST import no sibling module and hold the helpers the other modules share (`ROOT`, `TT`, `SIO`, `TEMPLATES`, `run`, `docs`, `sio`, `find_project`, `env`, `tier_roots`, `docs_root`, `is_prototype`); `lifecycle_init`, `lifecycle_change`, `lifecycle_sources` and `lifecycle` MUST import them from it, so the modules have no import cycle (`lifecycle_change` also imports the layout tables of `lifecycle_init`), and `lifecycle.py` MUST stay the only file the launchers run.
