---
id: ADR-ISSUE-5
title: Standard library only for the issue client
status: active
version: 0.2.0
rev: 0
page: ARCH.ISSUE
slot: decisions
hash: d8b7212e8ac2
order: 5
reverse_engineered: true
---

D1: The issue client uses the Python standard library only: its own front-matter codec, `urllib` for forge REST, `sqlite3`, `http.server`.
O1: rejected: PyYAML and an HTTP client library — dependencies the plugin would carry and keep current, for a format the client writes itself.
C1: The front-matter codec reads only the YAML subset the client writes, plus modest hand-written variations.
