---
id: TC-2
title: Context block and host checks
verifies: [C2, C5, C6, C7]
---

Check with `HOME` pointed at a scratch folder: without `~/.claude/CLAUDE.md` the check reports "context block
missing"; `--repair` appends the template; editing one line inside the block makes the next run report that
it differs and leaves the file byte-identical even with `--repair`; the last line is `specitout setup
(claude): <n> problem(s)` and the exit status non-zero. No automated test yet.
