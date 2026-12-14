---
id: SRC-21
title: "Audit of the plugins: defects, contradictions and optimizations, with the decisions on audit cadence and red health"
recorded: 2026-12-14
---

> Prompt, 2026-12-14: "audit the plugins for inconsistencies / contradictions / optimizations". The audit found: policy marks survive a subagent's compaction; a command holding `policy need` skips the guard; a design page asks for implementation profiles; agent-filed issues wait at the retired label `under-review`; `sio change apply` reads only `review.specify`; the red-health rule is not enforced; documented commands that do not exist; shared policies that describe SpecItOut's process to VibeItOut's agents; auditors that share one worktree and have no common issue; two output formats in one agent; SIO-Vault skills that call `sio-delegate`; a setup check that demands a context block SIO-Vault makes redundant; and policies loaded late or without need. The developer accepted the proposal to fix these in four issues, with both recommended decisions: an audit is due every 10 issues or when code health turns amber or red, ignoring document signals; and red health holds back new features in `vio run next`, with an explicit override.
