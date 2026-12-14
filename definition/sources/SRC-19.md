---
id: SRC-19
title: "Model delegation: per-agent models, effort, context caps, delegation defaults and the cost ledger"
recorded: 2026-12-14
---

> Prompt, 2026-12-14: "Review the plugins' agents, skills, and policies.  Identify where we could optimize tokens and performace through model delegation." The review recommended: fix the cost ledger, which counts a subagent's records again and lacks the agent name; emit an effort per agent; cap the implementer's context; run the prototype-implementer on Sonnet for refactor issues first, on Opus when an issue is complex or a retry; design-triager to Sonnet; issue-reviewer to Sonnet for triage that is not a bug; review-packer, test-planner and project-initializer to Haiku as a trial; a rule for ad-hoc agents; shipped defaults for the delegation functions summarize and commit-message (Haiku), docs-page, test-scaffold and review-lint (Sonnet); script-like skills vibe-status, sdd-trace and sdd-build forked on a cheap model; and model overrides limited to the aliases the Agent tool takes. Prompt, same day: "Recommendations look good, proceed then build and install the new version of the plugins."
