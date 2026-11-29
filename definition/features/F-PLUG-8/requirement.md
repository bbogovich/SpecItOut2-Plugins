---
id: F-PLUG-8
title: Generated agents and skills, checked at build
status: active
version: 0.2.0
rev: 0
page: FEAT.PLUG
slot: features
order: 8
source: [SRC-12, SRC-14, SRC-18]
requires: [F-PLUG-1]
reverse_engineered: true
hash: da6b008bfc95
---

G1: Agent and skill definitions are context like any other document; hand-written copies drift, so they are generated from one source and checked at every build.
C1: Each plugin's agents are generated at build from its agent registry (`src/agents/registry.json`), each agent's body, and shared blocks written once; skills are generated from `src/skills.py`.
C2: Every generated agent states its plugin version, its default model, the policies it loads first and what it never does.
C3: The build refuses skills whose name does not match their folder, that lack a description, or that exceed their size budget, and an agent file the registry does not list.
C4: SIO-Vault is standalone: the build refuses any of its skills, agents or policies that refer to `sio-policy`.
AC1: A skill with a mismatched name fails its plugin's build.
AC2: Every released agent file starts with front matter carrying `model:` and a generated marker naming its build script.
