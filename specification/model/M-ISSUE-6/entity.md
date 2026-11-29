---
id: M-ISSUE-6
title: Forge metadata
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: entities
hash: f034bce3bbf5
order: 6
reverse_engineered: true
---

F1: hidden block: map · `<!-- specitout: {"type", "actor", "anchor"} -->` at the end of a forge issue body, or `{"actor"}` on a forge comment
F2: metadata comment: text · the marker line `**SpecItOut metadata** — written by sync, not discussion. …`, then a fenced `json` block with `priority`, `depends-on`, `spec-refs`, `spec-version`, `links`, `state-reason`
I1: The hidden block of an issue body MUST never be rewritten after creation.
I2: A metadata comment MUST NOT become a comment on the branch.
