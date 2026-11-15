---
name: sdd-test-plan
description: Use when the last issue of a work item has merged, or test results or the Product Owner's acceptance must be recorded: verification and acceptance items created, run, decided and accepted.
---

# sdd-test-plan

1. `sio-policy need test-first issues-client`.
2. Delegate `test-planner` with the work item: it files the verification issue (type `test`) and adds
   the items with `sio items add`.
3. Delegate `tester` with the work item: it runs each item, records observations with
   `sio items result`, and files a bug for each failure (`--bug`); bugs continue in `sdd-correct`.
4. Report `sio items status --work-item <W>`. QA and the PO decide each item: record their word as
   `SPECITOUT_ACTOR=human:<alias> sio items result <V-n.k> --outcome pass|fail|skip`, never your own.
5. When every acceptance item has passed, the PO accepts:
   `SPECITOUT_ACTOR=human:<po> sio items accept --work-item <W>`.
6. Record cost (`sio-cost mark` / `sio-cost record`, policy `delegation`).

Agents: start `tester`, `test-planner` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
