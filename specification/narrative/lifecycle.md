---
title: "SpecItOut lifecycle and workflows"
spec_version: 0.1.0
status: draft
updated: 2026-11-29
page_id: LIFE.1
---

# SpecItOut lifecycle and workflows

The lifecycle commands of the SpecItOut plugin, as built. Each `sio` subcommand named in a clause is a component
of the element that provides it: `sio env`, `init`, `context`, `change`, `handoff`, `reconcile` and `source` of the
lifecycle CLI (A-LIFE-1); `sio templates` of the template engine (A-LIFE-2); `sio items`, `correct`, `release`,
`coverage`, `plan` and `config` of the stage steps (A-LIFE-3); `sio proto` of the prototype reader (A-LIFE-4); the
skills and agents of A-LIFE-5; `bin/sio`, `route.sh`, `check_setup.sh` and the host files of A-LIFE-6; and
`publish_pages.sh` of A-LIFE-7. The implementation profiles (`impl-*`) and the lifecycle policies are covered as
one requirement each (R-LIFE-007, R-LIFE-028).

Every command prints JSON (except `sio context`) and refuses with a message rather than guessing. Requirements
that carry over the earlier specification (SRC-17) say so in their prose.

<!-- slot: reqs -->

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
