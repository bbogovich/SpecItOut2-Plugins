---
id: A-PLUG-4
title: Policy guard
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: elements
order: 4
realizes: [F-PLUG-4]
level: module
reverse_engineered: true
hash: dd16c228ec39
---

P1: provides: `sio-policy need|show|list|audit|guard|record|start` and `policy.py hook session-start|pre-tool|post-tool|stop`
P2: provides: `decide(event)`, the host-neutral decision used by the hooks and the `guard` command
U1: uses M-PLUG-2 — the plugin's merged registry
K1: The policy guard MUST NOT make a session fail: an internal error in a hook allows the call.
K2: The policy guard MUST decide the same way for every host, after mapping the host's tool names.
D1: owns: the session marks under `policy-sessions/`
<!-- file: prose.md -->
`shared/scripts/policy.py` with `shared/hooks/hooks.json`; SpecItOut's OpenCode adapter
(`SpecItOut/hosts/opencode/specitout/server.ts`) relays to its `guard`, `record` and `start` commands.
