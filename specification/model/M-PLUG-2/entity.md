---
id: M-PLUG-2
title: Policy registry (registry.json)
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: entities
order: 2
reverse_engineered: true
hash: 83b88bba3d64
---

F1: version: integer — `1`
F2: topics: map · key topic name — each topic's `file` (in `policies/`), `summary`, optional `bash` (regular expressions on shell commands), `paths` (regular expressions on project-relative paths) and `profile` (an implementation profile topic)
F3: origin: string — added by the build: `shared` or the plugin id
F4: extend: map — in a plugin registry only: extra `paths` or `bash` for a shared topic
F5: _comment: string — explanation for maintainers
R1: merges: → M-PLUG-2 (1) — the shared registry (`shared/policies/registry.json`) into each plugin's (`<Plugin>/policies/registry.json`)
I1: A topic name MUST be either shared or own, never both.
I2: Every `policies/*.md` file MUST belong to exactly one topic.
