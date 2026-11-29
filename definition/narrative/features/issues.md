---
title: "Features: Issue client"
def_version: 0.1.0
status: draft
updated: 2026-11-29
page_id: FEAT.ISSUE
---

# Features: Issue client

The issue client is how agents, people and the desktop app keep a project's issues: on an orphan `issues`
branch of the project's own repository, through one command line (`sio issues …`, or `vio issues …` in a
VibeItOut prototype) and a loopback HTTP API, with the process's gates enforced by the client itself. A
project may keep its issues locally or on GitHub or Gitea, kept in step both ways, and moved there later with
every number intact. A durable work queue lets runs claim, work and finish issues without colliding.

<!-- slot: features -->

## Revision history

| Version | Date | Change |
|---|---|---|
| 0.2.0 | 2026-11-29 | Page created |
