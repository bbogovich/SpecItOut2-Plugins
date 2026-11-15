---
name: vibe-plan
description: Use to turn existing documents (proposals, specs, PDFs, notes, a codebase to port) into a staged implementation plan for a VibeItOut prototype, forming a new issue queue or amending the current one.
---

# vibe-plan

1. `sio-policy need vibe-flow vibe-queue definition spec-format change-control issues-client delegation`. `sio-cost mark <task> --issue <n>` first; `sio-cost record --issue <n>` last (policy `delegation`).
2. `sio source ingest --file F [--file F …] --title T` → `ING-n`.
3. Delegate `prototype-planner` with `ING-n`; it writes `definition/sources/ING-n.plan.md` (stages, issue
   drafts, amendments, reuse, questions). Ask its questions; revise until the developer confirms.
4. Per stage, in order: define and specify its features as `vibe-change` step 3 does; then
   `sio issues create … --spec-ref … --depends-on … --milestone "S<k>: <name>" --priority …` and
   `sio issues label <id> --set ready`. Amend open issues with `sio issues edit` plus a reason comment; never rewrite
   a body or close one.
5. `sio issues enqueue <ids…> --action implement --plan` in stage order; `sio commit <first issue> --summary "plan ING-n"`.
6. Report stages, issues, amendments and `sio run status`.

Agents: start `prototype-planner` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs`, `sio-policy` and `sio-cost` are this plugin's `bin/` commands; `sio-vault` comes from the VaultItOut plugin (on the PATH while VibeItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
