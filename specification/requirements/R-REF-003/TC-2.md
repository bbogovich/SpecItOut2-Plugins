---
id: TC-2
title: Filters
verifies: [C5]
---

`sio-ref search "<terms>" --book nosuch` exits 1 with `unknown book: nosuch`; `--category architecture` keeps
only books of the `Architecture` folder. No automated test yet.
