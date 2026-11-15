---
name: vibe-change
description: Use for every request to build, change, fix or refactor something in a VibeItOut prototype: defines, specifies and queues it as issues for the queue to build. Never writes code.
---

# vibe-change

1. `sio-policy need vibe-flow definition spec-format change-control conventions delegation`. `sio-cost mark <task> --issue <n>` first; `sio-cost record --issue <n>` last (policy `delegation`).
2. Classify the prompt as vibe-flow says. Answer a question in conversation; ask now if the intent is
   ambiguous.
3. In the docs worktree: define (features, acceptance criteria, `requires`), then specify (requirements,
   A-/M- items, test cases), as drafts and records; `sio-docs release --bump minor` per tier changed.
4. Queue: `sio-docs order <R-IDs>`, then one issue per buildable step in that order:
   `sio issues create --type feature|bug --title … --body "<the prompt, verbatim> …" --spec-ref … --depends-on …`,
   `sio issues label <id> --set ready`, and `sio issues enqueue <ids…> --action implement --plan`.
5. `sio commit <first issue> --summary "define and specify: …"` (documents only).
6. Report the items, versions and issues, and `sio run status`.

Tools: `sio`, `sio-docs`, `sio-policy` and `sio-cost` are this plugin's `bin/` commands; `sio-vault` comes from the VaultItOut plugin (on the PATH while VibeItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
