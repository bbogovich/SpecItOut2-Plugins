---
id: TC-2
title: Routing, overwrite and defaults
verifies: [C3, C4, C6, C11]
---

`sio-vault capture "Some fact" --type toolchain` writes `0-Inbox/some-fact.md` with tags `toolchain`;
`sio-vault memory "Use X" --project p` writes `Memory/p/use-x.md` with tags `ai-note`, `memory` and `p`; a
second identical capture returns `status: exists` and leaves the file's bytes unchanged; `sio-vault log` with
no entry exits 2 with `daily log requires entry text`. No automated test yet.
