---
id: R-LIFE-022
title: Graduated prototype status
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-9, SRC-18]
reverse_engineered: true
hash: f37a620d7f01
---

C1: `sio proto` MUST refuse a project whose manifest has no `graduated_from` or no reference named `Proto`, saying it graduates with VibeItOut's `vio graduate --to`.
C2: Every `sio proto` command MUST print JSON, and an error as `{"error": …}` with exit code 1, and a usage error with exit code 2.
C3: The prototype's code tag MUST be the reference's `tag` (else `graduated_from.tag`), its documents tag `docs_tag` (else `<tag>-docs`), and its issues ref `graduated_from.issues_tag` (else `issues`).
C4: `sio proto status` MUST print the project, the prototype, its repository, the tags, the frozen tier versions, the titles of `SRC-1`…`SRC-4` found in the definition's sources, the review preset, the known gaps, the health status, `problems` and `next`.
C5: The problems MUST include a missing prototype repository, a missing tag, no `SRC-1`…`SRC-4`, and a review preset other than `fast-track`.
