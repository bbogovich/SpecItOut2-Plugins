---
id: ADR-ISSUE-3
title: Queue state and staleness are derived, never stored
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: decisions
hash: f4a8a58be46a
order: 3
reverse_engineered: true
---

D1: An issue's queue state and an entry's staleness are derived on every read, never stored; liveness is read from the pid in the run id.
O1: rejected: a heartbeat written by the run — a crashed run writes nothing, and the writes would churn the branch.
O2: rejected: treating unknown liveness as dead — it would hand a live run's issue to a second agent.
C1: A one-shot command mints an unowned run id, whose liveness reads unknown (`stale: null`).
C2: A reused pid reads as alive, which keeps an entry locked until someone cancels it.
