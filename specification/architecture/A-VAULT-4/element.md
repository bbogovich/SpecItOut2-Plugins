---
id: A-VAULT-4
title: Write path
status: active
version: 0.2.0
rev: 0
page: ARCH.VAULT
slot: elements
order: 4
level: module
realizes: [F-VAULT-5, F-VAULT-6, F-VAULT-7]
reverse_engineered: true
hash: 9e98de0b5038
---

P1: provides: `capture_note`, `capture_memory`, `capture_troubleshooting`, `append_daily_log` (`runtime/specitout/vault/capture.py`)
P2: provides: `link_notes`, `unlink_note`, `check_link_targets` (`capture.py`); `edit_note` (`edit.py`); `meta_note` (`meta.py`)
P3: provides: `move_note`, `delete_note`, `merge_notes`, `relink`, `supersessions`, `inbox`, `terms`, `rename_term`, `declare` (`organize.py`)
P4: provides: `mark_superseded`, `backfill` (`staleness.py`); `backfill_plan`, `apply_plan`, `infer_from_cwd` (`projects.py`)
U1: uses A-VAULT-2 — re-index what was written
U2: uses A-VAULT-5 — the near-copy check `write_check` and the detached key generation `spawn_auto`
K1: The write path MUST check every path it writes against `readOnlyPrefixes` first (`_assert_writable`).
K2: The write path MUST validate links (vocabulary, strong `relates-to`, targets) before writing anything.
K3: The write path MUST index what it wrote before returning.
