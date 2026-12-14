---
id: TC-3
title: No context block for Claude Code
verifies: [C6]
---

With host `claude` and a `CLAUDE.md` without the block, or with another text, the check reports nothing about it and `--repair` leaves the file alone; with host `qwen` a missing block is reported. The template names no personal vault path.
