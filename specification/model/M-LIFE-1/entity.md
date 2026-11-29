---
id: M-LIFE-1
title: Project manifest
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: entities
order: 999
reverse_engineered: true
hash: 9cf29f8fb74b
---

F1: project: string · the repository folder's name
F2: kind: string or list · `definition`, `design`, `specification`, `implementation` (or `prototype`, VibeItOut's)
F3: forge: string · `none` at init, or the forge chosen later
F4: tiers: map tier → {repository, source?, version?, docs?, docsPrefix?} · where every tier of the product lives, relative to this repository
F5: review: {preset, specify?, default?, release?} · `{"preset": "standard"}` at init
F6: specVersion: string or null · the implementation's pin; `null` at init
F7: upstream: map name → {repository, pin?} · the projects this one reads from (reconcile)
F8: implementation: {kind, language, platforms, framework, targets, dependencies, template, profiles, build, test, lockfiles, site} · an implementation repository only
F9: graduated_from, references: object, list · written by VibeItOut's graduation; read by `sio proto`
F10: docs: {worktree} · a prototype's docs worktree (VibeItOut)
I1: A manifest's `kind` MUST name exactly the tiers its repository holds.
I2: `.specitout/sdd.json` MUST be the only place a client reads the tier paths from.
