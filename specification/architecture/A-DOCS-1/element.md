---
id: A-DOCS-1
title: Documents tool command line
status: active
version: 0.7.1
rev: 2
page: ARCH.DOCS
slot: elements
order: 1
hash: 03b26301ea38
realizes: [F-DOCS-1, F-DOCS-2, F-DOCS-3, F-DOCS-6, F-DOCS-8, F-DOCS-10]
level: module
reverse_engineered: true
refs: [A-DOCS-2, A-DOCS-3, A-DOCS-4]
---

P1: provides: the launchers `sio-docs` (SpecItOut) and `vio-docs` (VibeItOut), which run `shared/lib/sio_docs.py` (the entry point: the authoring, release, reading and promote commands, the ledger dispatch, the parser and `main`; it imports the other modules and re-exports their public names for importers such as `lifecycle.py` and `promote.py`) with `--root <project>` (default `.`)
P2: provides: the commands `build`, `check`, `map`, `coverage`, `show`, `changes`, `new`, `draft`, `record`, `release`, `collapse`, `lens`, `suspects`, `repin`, `locate`, `order`, `ledger record|status|diff|page`, `promote` and `rename` (`main` and the `cmd_*` functions)
U1: uses A-DOCS-2 — read, change and replay items
U2: uses A-DOCS-3 — build and check the site
U3: uses A-DOCS-4 — pins, suspects and prerequisite order
K1: The command line MUST use the Python standard library only.
K2: A refused command MUST stop with a message naming the item or option and a non-zero exit status, writing nothing.
K3: `sio_docs.py` MUST stay the only file the launchers run, and the sibling modules MUST import one another without cycles (`sio_items`, `sio_changes`, `sio_tiers`, `sio_build`, `sio_ledger`, `sio_docs`, in that order).
D1: owns: change sets (`changes/<version>.md`), `VERSION`, ledger records and the status page
