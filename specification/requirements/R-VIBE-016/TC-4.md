---
id: TC-4
title: Code status and audit mark
verifies: [C4, C5]
---

The result carries `code_status` and `audit_due`; one suspect with clean code gives `status` amber and `code_status` green; `--mark-audit` records `code_status`.

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10b_audit_due_follows_code_status_and_cadence` — `audit_marked.code_status` equals `code_status`, and `audit_due` follows it.
