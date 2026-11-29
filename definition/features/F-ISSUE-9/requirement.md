---
id: F-ISSUE-9
title: Anchored issues and page notes
status: active
version: 0.2.0
rev: 0
page: FEAT.ISSUE
slot: features
hash: 179244ab8a26
source: [SRC-5, SRC-17]
order: 9
reverse_engineered: true
---

G1: A reader of a documentation site needs to raise an issue, or leave a remark, on the exact passage being read.
C1: An issue may carry an anchor: the page, its heading path, the block, a short quote and the specification version (or the docs commit on an implementation site).
C2: A page note is a write-once remark on a page that is not an issue; it can be promoted once into an issue with the same anchor.
AC1: `sio issues list --anchor-page app/x.md` returns the open issues anchored on that page, with their anchors and without bodies.
AC2: `sio notes edit` is always refused, and `sio notes promote` files an issue linked `promoted-from note:<n>` and sets the note's `promoted-to` once.
