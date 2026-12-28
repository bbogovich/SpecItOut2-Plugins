---
title: "Features: Plugin packaging and shared infrastructure"
def_version: 0.10.0
status: draft
updated: 2026-12-28
page_id: FEAT.PLUG
---

# Features: Plugin packaging and shared infrastructure

How the three plugins are built, released and installed, and the infrastructure SpecItOut and VibeItOut
share: the command launchers, on-demand policies and their guard, model allocation and delegation, token-cost
accounting, and installation into OpenCode. Its users are the developer who maintains and installs the plugins
and the agents that call these commands in every session.

### F-PLUG-1 — Build and release the plugins with one command

**Problem.** Three plugins share most of their code, and Claude Code caches an installed plugin by its
version: a plugin rebuilt with new contents under an old version never reaches anyone who installed it.

**Change.** One build stages, tests, validates and releases all three together. A release is a folder per
version under the git-ignored `release/`, which is also the marketplace; a release that already exists is kept
only when it is byte-identical.

Migrated from R-INST-005 of the earlier specification (SRC-17): its versioning rule (a build refuses a plugin
whose contents differ under the same version) holds as built; its single-plugin and per-user-scope wording does
not (there are now three plugins, SpecItOut and VibeItOut enabled per project).

### F-PLUG-2 — Shared sources with one home, shipped under each plugin's command names

**Requires:** F-PLUG-1

**Problem.** Copying shared files into each plugin's folder left duplicate copies of the same policies and
scripts that drifted apart.

**Change.** Sources live once (a plugin's own folder, or `shared/`), and only the release combines them. The
shared copy names SpecItOut's commands; VibeItOut's copy is renamed while it is staged (ADR-PLUG-4).

### F-PLUG-3 — Commands that run from anywhere, and a setup check

**Requires:** F-PLUG-1

**Problem.** Commands reached through links lost track of their plugin, and a session in a prototype could
silently run SpecItOut's `sio` instead of VibeItOut's.

**Change.** Every launcher resolves its own links before locating the plugin. A routing script picks the
plugin by the nearest project manifest. One script checks and repairs the setup a plugin cannot carry itself.

Migrated from R-INST-001, R-INST-006 and R-INST-007 of the earlier specification (SRC-17): the single setup
check, its repair-only-when-asked behaviour and the managed global block hold as built (R-PLUG-013).

### F-PLUG-4 — Policies loaded on demand and enforced by a guard

**Requires:** F-PLUG-2

**Problem.** Loading every policy into every session costs context on work that never needs it; loading none
lets an agent act without the rules.

**Change.** Policies load on demand, once per context, and the guard enforces the cases that need them.

Merged from F-STAF-3 of the earlier definition (SRC-18): its scoped steering (rules that load by path or
command pattern rather than always) is what the registry's `paths` and `bash` patterns do as built.

### F-PLUG-5 — Model allocation and delegation of self-contained work

**Problem.** Running every task on one frontier model in the active session exhausts quotas on work a smaller
model or a local one does well.

**Change.** A table of functions and a per-agent model table, both overridable in the global configuration,
and one convention for running a delegate outside the session (policy `delegation`).

Merged from F-AGNT-1 of the earlier definition (SRC-18): "model by job" and the agent contract shared by every
agent hold; the catalogue and triggers it described are now the agent registries (F-PLUG-8).

### F-PLUG-6 — Token cost per task, issue and requirement

**Problem.** Without per-task numbers, a change of model or workflow cannot be judged.

**Change.** Marks are ordinary commands found again in the transcript, so nothing is stored between calls; a
record covers the time since the previous record.

### F-PLUG-7 — Install a plugin into OpenCode

**Requires:** F-PLUG-4

**Problem.** OpenCode has no plugin bundle: hooks, skills, agents and instructions each live in their own place.

**Change.** One installer, shared by the plugins, writes each part where OpenCode looks for it, and converts
Claude Code agent definitions to OpenCode's format.

### F-PLUG-8 — Generated agents and skills, checked at build

**Requires:** F-PLUG-1

**Problem.** Hand-written agent files cited no process version and drifted from each other.

**Change.** Agents are generated from a registry plus bodies and shared blocks; the build checks skills and
agents against budgets and the policy audit.

Migrated from F-AGNT-1 of the earlier definition (SRC-18): generation from one catalogue and one contract
written as shared blocks hold as built; triggers in `sdd.json` and the agent counts per layer do not.

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.10.0 | 2026-12-28 | guard failures: protected files stay protected; VibeItOut in OpenCode (#45, #46, #47) |
| 0.4.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21) |
| 0.3.0 | 2026-12-14 | Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19) |
| 0.2.0 | 2026-11-29 | Page created |
| 0.4.0 | 2026-12-14 | Audit of the plugins: guard, gates, audit cadence, commands and wording (SRC-21) |
| 0.3.0 | 2026-12-14 | Model delegation: models, effort, context caps, defaults and a correct cost ledger (SRC-19) |
| 0.2.0 | 2026-11-29 | Page created |
