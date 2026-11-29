---
id: TC-1
title: Apply
verifies: [C1, C2, C3, C4, C5, C6, C7, C8]
---

No automated test yet. In a consolidated project with the `standard` preset: with an open draft apply is refused;
without `approved` it is refused and `VERSION` is unchanged; after labelling `approved`, apply prints the new
version and `check: OK`, `git log main` shows `Merge change/<n>: <version>`, `git tag` lists `change-<n>`, the
branch is gone and the issue is closed with the label `applied`. In a prototype no `approved` label is needed.
