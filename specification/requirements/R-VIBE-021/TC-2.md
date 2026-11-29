---
id: TC-2
title: Registration, frozen prototype, robustness
verifies: [C1, C2, C6]
---

`VibeItOut/hooks/vibe-hooks.json` has the matcher `Edit|Write|MultiEdit|NotebookEdit` and `timeout: 10`; after a freeze a Write to `<docs>/definition/x.md` is denied with the C2 reason; malformed input exits 0 with no output. No automated test yet.
