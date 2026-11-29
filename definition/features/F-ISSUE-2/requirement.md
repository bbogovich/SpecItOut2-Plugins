---
id: F-ISSUE-2
title: One issue client for agents, people and the app
status: active
version: 0.2.0
rev: 0
page: FEAT.ISSUE
slot: features
hash: 12bdc44608c0
source: [SRC-3, SRC-12, SRC-14, SRC-17]
order: 2
reverse_engineered: true
---

G1: Agents, skills, people and the desktop app must all read and write issues the same way, so that a rule enforced once holds everywhere.
C1: `sio issues …` is the one command surface: `list`, `labels`, `show`, `comments`, `create`, `comment`, `label`, `edit`, `edit-comment`, `close`, `reopen`, `queue`, `enqueue`, `dispatch`, `start`, `finish`, `cancel`, `resume`, `forge`, `migrate` and `sync`.
C2: Every command prints exactly one JSON document on standard output, errors included, so an agent never parses prose.
C3: Every write names its actor, `human:<name>` or `agent:<name>`.
C4: The desktop app reaches the same operations over a loopback HTTP API that contains no issue logic of its own.
C5: In a VibeItOut prototype the same client runs as `vio issues …`, presenting the prototype as an implementation project.
AC1: A successful command exits 0, a refused one exits 1 and a malformed one exits 2, each with one JSON document on standard output.
AC2: A write without an actor is refused.
AC3: A request through the HTTP API returns what the same CLI command returns.
AC4: In a project whose manifest says `kind: prototype`, `vio issues create --type feature --spec-ref R-X-001` succeeds, and the SpecItOut client refuses the project, naming `vio`.
