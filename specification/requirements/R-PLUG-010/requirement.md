---
id: R-PLUG-010
title: SIO-Vault build step
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 10
source: [F-PLUG-8]
constrained_by: [A-PLUG-2]
requires: [R-PLUG-002]
reverse_engineered: true
hash: 9c96319bf17b
pins: [specification@0.7.1]
---

C1: The SIO-Vault build step (`scripts/build_sio_vault.py --runtime <runtime>`) MUST replace `lib/specitout` with only `specitout/__init__.py`, `specitout/config.py` and the trees `specitout/vault`, `specitout/hosts` and `specitout/ref` of the runtime, without caches.
C2: The SIO-Vault build step MUST report each skill, agent or policy whose text contains `sio-policy`.
C3: Within 30 seconds each, `bin/sio-vault stats`, `bin/vg stats` and `bin/sio-ref stats` MUST print JSON on standard output.
C4: `bin/vault-policy` MUST exit 0 with output containing `vault`.
C5: `scripts/vault_hook.py session-start` given `{}` MUST print hook JSON whose `hookSpecificOutput.additionalContext` contains `notes` and not `UNAVAILABLE`.
C6: The SIO-Vault build step MUST print `sio-vault <version>: <n> runtime files bundled — OK`, or each problem as `FAIL <problem>` and `<n> failure(s)` with exit 1.
