---
id: TC-1
title: Context bundle
verifies: [C1, C2, C3, C4]
---

No automated test yet. File an issue with `--spec-ref R-X-001 --spec-ref F-X-1` in a consolidated project holding
both items; `sio context <n>` prints the title line, the body, `# R-X-001 @ …` with the lens output, `# F-X-1 @ …`,
and a final `sources:` line.
