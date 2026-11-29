---
id: TC-2
title: Routing errors
verifies: [C5, C6]
---

Check: `route.sh` with no argument exits 2 with the usage; in a prototype with no VibeItOut beside the plugin
and `SPECITOUT_VIBEITOUT_ROOT` unset it exits 2 with the JSON error. No automated test yet.
