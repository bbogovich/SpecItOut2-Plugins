---
id: SRC-26
title: "Best-practices report 2026-12-28: proposals 1-3 accepted"
recorded: 2026-12-28
---

> Prompt, 2026-12-28 (the developer, answering the best-practices report and its question "Should I queue proposals 1–3 as issues through `vibe-change`?"): "ok on proposals."
>
> The accepted proposals, as reported: (1) Make the OpenCode guard see edits: the adapter looks for `filePath`, but OpenCode 2 sends `path`, and `patch` sends only `patchText`; read both names, extract the paths from patches, and test the adapter itself. (2) Make hard refusals fail closed: any guard error currently allows the action; move the refusals into their own hook with `onFailure: "block"` (Claude Code 2.1.295+), keep policy loading fail-open, and cover common shell writes too. (3) Add a VibeItOut adapter for OpenCode: it has none, so prototypes get no guard there.
