---
id: A-PLUG-7
title: OpenCode installer
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: elements
order: 7
realizes: [F-PLUG-7]
level: module
reverse_engineered: true
hash: d79b7b0f03ec
---

P1: provides: `python -m specitout.hosts.opencode --plugin ROOT [--project DIR] [--config-dir D] [--check | --uninstall]`
P2: provides: `convert_agent(text, plugin, filename)` and `Installer`
U1: uses M-PLUG-1 — the plugin's name
K1: The OpenCode installer MUST NOT overwrite a file it did not generate.
D1: owns: the `plugins/<name>` link, the generated agents and its entries in `opencode.json`
