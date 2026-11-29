---
id: TC-1
title: Audit at build
verifies: [C1, C2, C3, C4, C5, C6, C7]
---

Run by the SpecItOut and VibeItOut build steps (R-PLUG-008.C7, R-PLUG-009.C5) and by `check_setup.sh` on every
build or check. Check: adding an unregistered `policies/x.md` to a plugin fails its build with "policies/x.md
is in no registry topic"; copying a long sentence from one policy into another fails it with "rule stated
twice". No automated test of the failing cases yet.
