---
id: ADR-PLUG-2
title: Standard library only
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: decisions
order: 2
reverse_engineered: true
hash: d7d36a4a02cb
---

D1: The build, the launchers, the policy guard, the delegation runner, the cost recorder, the OpenCode installer and the bundled runtime use only the Python standard library and POSIX shell.
O1: rejected: third-party packages — each is a lasting liability (policy `dependencies`) and would need installing into every host's Python.
C1: The plugins run with any `python3` on the machine, without a virtual environment.
C2: SpecItOut's OpenCode adapter (`server.ts`) is TypeScript only because OpenCode loads plugins in that form.
