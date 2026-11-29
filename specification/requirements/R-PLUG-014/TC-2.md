---
id: TC-2
title: Token storage
verifies: [C4, C5]
---

Check with `HOME` in a scratch folder: `python -m specitout.sio config --set-token github=x` prints
`"stored": true`, `"mode": "0600"` and no `x`; the file's mode is 0600; `--set-token forgejo=x` exits 2;
`config` lists `github` in `backends_with_tokens`. No automated test yet.
