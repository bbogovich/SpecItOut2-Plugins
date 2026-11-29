---
id: F-PLUG-2
title: Shared sources with one home, shipped under each plugin's command names
status: active
version: 0.2.0
rev: 0
page: FEAT.PLUG
slot: features
order: 2
source: [SRC-12, SRC-14]
requires: [F-PLUG-1]
reverse_engineered: true
hash: d08a152ecd70
---

G1: SpecItOut and VibeItOut ship many of the same files (clients, guard, hooks, templates, shared policies); each file must have one home in the sources, yet each plugin must be self-contained once built and VibeItOut's commands must not collide with SpecItOut's.
C1: A file both plugins ship lives once in `shared/`, laid out like a plugin; the build adds it to SpecItOut's and VibeItOut's releases, never to SIO-Vault's.
C2: VibeItOut's release names its commands `vio`, `vio-docs`, `vio-policy`, `vio-cost` and `vio-delegate` where shared/ says `sio…`.
C3: The shared policy topics are merged into each plugin's policy registry at build time, beside the plugin's own topics, and a plugin can extend a shared topic's guard patterns.
C4: Each release bundles the Python runtime (`runtime/specitout`) as `lib/specitout`, so it runs without the repository.
AC1: A file present both in a plugin folder and in `shared/` fails the build, naming the file.
AC2: VibeItOut's release has `bin/vio-docs` and no `bin/sio-docs`, and its policy texts name `vio-policy` while files under `templates/` keep `sio`.
AC3: A released plugin's `policies/registry.json` marks every topic with `origin` `shared` or the plugin's id.
AC4: A released plugin's launchers run with the repository moved away (they use only `lib/specitout`).
