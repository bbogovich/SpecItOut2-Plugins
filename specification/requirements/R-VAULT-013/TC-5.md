---
id: TC-5
title: Embedder setup
verifies: [C11]
---

`setup_embedder.sh --prefix <tmp> --model bge-small` leaves `<tmp>/bin/vg-embed` executable and
`<tmp>/models/bge-small-en-v1.5/` with files whose SHA-256 match the script's; a corrupted download stops with
`checksum mismatch`. No automated test yet.
