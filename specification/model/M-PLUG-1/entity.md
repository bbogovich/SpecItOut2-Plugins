---
id: M-PLUG-1
title: Plugin manifest (plugin.json)
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: entities
order: 1
reverse_engineered: true
hash: f476779206cb
---

F1: name: string · key — the plugin id: `sio-vault`, `specitout` or `vibeitout`
F2: version: string — the released version, e.g. `2.0.0-proposal.41`
F3: description: string — what the plugin does
F4: author, license, keywords — `license` is `MIT`
F5: defaultEnabled: boolean — `false` for SpecItOut and VibeItOut (enabled per project)
F6: hooks: path — VibeItOut's `./hooks/vibe-hooks.json`
R1: released as: → M-PLUG-3 (1) — `release/<name>/<version>/`
I1: A changed plugin MUST carry a new `version` before it is released.
