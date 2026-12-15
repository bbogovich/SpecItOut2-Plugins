---
id: TC-4
title: When an audit is due
verifies: [C9]
---

Suspects alone: `audit_due` false. Amber code signals and no audit yet: true; after `--mark-audit` with the same signals: false; when they turn red: true. Ten issues since the audit: true.

`VibeItOut/tests/test_vibe.py`: `VibeFlow.test_10b_audit_due_follows_code_status_and_cadence` — covers each case, with `audit_every` set to 1 for the cadence.
