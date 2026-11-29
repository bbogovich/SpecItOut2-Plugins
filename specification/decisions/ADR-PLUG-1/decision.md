---
id: ADR-PLUG-1
title: One repository for three plugins; build output only in release/
status: active
version: 0.2.0
rev: 0
page: ARCH.PLUG
slot: decisions
order: 1
reverse_engineered: true
hash: 1c7632c7a3f9
---

D1: The three plugins and their shared runtime live in one repository holding sources only; every combined or generated file exists only in the git-ignored `release/`.
O1: rejected: one repository per plugin — they change together, and the shared files would be copied between repositories.
O2: rejected: copying shared files and generated output into each plugin's folder — duplicate copies drifted apart.
C1: A plugin source folder is not runnable; development uses `release/<plugin>/current`.
C2: A file in both a plugin folder and `shared/` fails the build (R-PLUG-002.C4).
