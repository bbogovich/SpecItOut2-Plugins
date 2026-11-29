---
id: TC-4
title: PDF helper setup
verifies: [C9]
---

`setup_ref.sh --prefix <tmp>` on macOS leaves an executable `<tmp>/bin/ref-pdf`; with `swiftc` off the `PATH`
it exits 1 naming `xcode-select --install`. No automated test yet.
