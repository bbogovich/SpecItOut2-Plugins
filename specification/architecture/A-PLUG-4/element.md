---
id: A-PLUG-4
title: Policy guard
status: active
version: 0.11.0
rev: 1
page: ARCH.PLUG
slot: elements
order: 4
realizes: [F-PLUG-4]
level: module
reverse_engineered: true
hash: 76cd2809867e
refs: [M-PLUG-2, R-PLUG-025]
---

P1: provides: `sio-policy need|show|list|audit|guard|record|start` and `policy.py hook session-start|pre-tool|post-tool|stop`
P2: provides: `decide(event)`, the host-neutral decision used by the hooks and the `guard` command
U1: uses M-PLUG-2 — the plugin's merged registry
K1: An internal error in the policy guard's session-start, pre-tool, post-tool and stop hooks MUST allow the call; one in the protection hook (R-PLUG-025) MUST refuse it.
K2: The policy guard MUST decide the same way for every host, after mapping the host's tool names.
D1: owns: the session marks under `policy-sessions/`
