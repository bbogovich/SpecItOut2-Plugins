---
id: TC-2
title: Validation
verifies: [C3, C4]
---

Check: `./build.sh` with `claude` installed prints `VALID <plugin>` per plugin; with `PATH` lacking `claude` it
prints the note and releases unvalidated. No automated test yet.
