---
id: F-ISSUE-3
title: Lifecycle labels and gates the client enforces
status: active
version: 0.2.0
rev: 0
page: FEAT.ISSUE
slot: features
hash: e54fce4fed37
source: [SRC-6, SRC-8, SRC-17]
order: 3
reverse_engineered: true
---

G1: The steps of the SpecItOut process must not depend on every agent remembering them: the client itself refuses a label or a change that skips a step.
C1: Each open issue carries exactly one lifecycle label, from the set its project's kind allows, and only types of that kind.
C2: The client chooses the starting label from the actor; an agent may file a complete issue straight at `ready`.
C3: Only a person may set `approved`.
C4: An implementation issue must cite the specification; a bug must be diagnosed (spec references and an analysis comment) before it moves on.
C5: A person's comment on an open definition, design or specification issue moves it to `feedback-provided`.
AC1: `sio issues label <id> --set approved` by `agent:claude` exits 1 and leaves the issue unchanged; by a `human:` actor on a specification issue it succeeds.
AC2: In an implementation project, `sio issues create --type feature` without `--spec-ref` exits 1, and `--type bug` without one succeeds.
AC3: A bug cannot be set to `diagnosed` until it has a spec reference and a comment.
AC4: In a specification project, `--type feature` and `--set in-progress` are refused.
