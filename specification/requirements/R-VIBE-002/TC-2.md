---
id: TC-2
title: Build failure and fallback identity
verifies: [C4, C7]
---

Break a tier template so `vio-docs build` fails: `vio init --apply` exits 1 quoting the build output. With no `user.email` configured, `git log -1 --format=%ae` on main is `vibeitout@localhost`. No automated test yet.
