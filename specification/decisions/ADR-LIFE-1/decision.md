---
id: ADR-LIFE-1
title: Lifecycle steps are scripts with JSON output
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: decisions
order: 999
reverse_engineered: true
hash: e746564b8b1e
---

D1: Every lifecycle step that more than one skill or agent performs is a standard-library Python command that prints JSON (or compact text), and skills call it instead of describing the step.
O1: rejected: steps spelled out in each skill — callers drifted apart and the prose cost context on every run.
O2: rejected: third-party CLI or document libraries — each is a dependency carried forever (policy `dependencies`).
C1: A skill stays under 80 lines.
C2: Irreversible steps (init, handoff, reconcile, config set) are dry runs until an explicit flag.
