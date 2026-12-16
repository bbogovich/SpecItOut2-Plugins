---
id: R-PLUG-004
title: Policy registry merge
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 4
source: [F-PLUG-2, F-PLUG-4]
constrained_by: [A-PLUG-1, M-PLUG-2]
requires: [R-PLUG-002]
reverse_engineered: true
hash: d964165b2483
pins: [specification@0.7.1]
---

C1: For a plugin that takes shared/, the release builder MUST write the staged `policies/registry.json` with every shared topic marked `"origin": "shared"` and every own topic marked `"origin": "<plugin id>"`.
C2: The merged registry MUST keep the plugin registry's other top-level keys (`_comment`, `version`, `extend`).
C3: An own topic named like a shared topic MUST fail staging with `<plugin>: own policy topics also in shared/: <names>`.
C4: For each topic named in the plugin registry's `extend`, the release builder MUST append each listed value to the shared topic's list of the same key, after the shared values and without duplicates.
C5: An `extend` entry naming a topic that is not shared MUST fail staging with ``<plugin>: `extend` names topics that are not shared: <names>``.
C6: The release builder MUST NOT modify the source registries.
