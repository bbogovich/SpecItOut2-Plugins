---
id: F-PLUG-7
title: Install a plugin into OpenCode
status: active
version: 0.2.0
rev: 0
page: FEAT.PLUG
slot: features
order: 7
source: [SRC-9, SRC-12]
requires: [F-PLUG-4]
reverse_engineered: true
hash: 8c71e7d73d63
pins: [definition@0.4.0]
---

G1: A developer using OpenCode (for example with a local model) wants the same plugins, which Claude Code loads as one unit but OpenCode reads from separate places.
C1: `sio-opencode` (SpecItOut) and `sio-vault-opencode` (SIO-Vault) install a plugin into OpenCode 2.x: the hooks adapter, the skills, the agents and, for SIO-Vault, the vault policies.
C2: SIO-Vault installs into the global OpenCode configuration; SpecItOut and VibeItOut install into one project.
C3: `--check` reports what is missing or stale without changing anything; `--uninstall` removes what the installer wrote.
C4: The installer never overwrites an agent file it did not write.
AC1: After installing, `--check` exits 0; after uninstalling, the adapter link and generated agents are gone and other configuration entries are kept.
AC2: Installing SpecItOut without `--project` is refused.
<!-- file: prose.md -->
**Problem.** OpenCode has no plugin bundle: hooks, skills, agents and instructions each live in their own place.

**Change.** One installer, shared by the plugins, writes each part where OpenCode looks for it, and converts
Claude Code agent definitions to OpenCode's format. VibeItOut has no launcher for it yet.
