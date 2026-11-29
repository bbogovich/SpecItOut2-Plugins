---
id: TC-2
title: Unusable configuration
verifies: [C7]
---

Check: with only `opencode.jsonc` in the configuration folder, installing `sio-vault` prints a PROBLEM naming
the JSONC file and exits 1; with a malformed `opencode.json`, the file is unchanged. No automated test yet.
