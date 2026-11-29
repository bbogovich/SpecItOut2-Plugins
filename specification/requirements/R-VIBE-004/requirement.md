---
id: R-VIBE-004
title: "Session files: settings, CLAUDE.md and .gitignore"
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 4
source: [F-VIBE-1, F-VIBE-2]
reverse_engineered: true
hash: 0b1ff507a309
---

C1: `vio init` MUST write `.claude/settings.json` on the code branch with `enabledPlugins["vibeitout@specitout-plugins"]: true`, merged into the existing file when there is one.
C2: `vio init` MUST refuse when the existing settings enable `specitout@specitout-plugins` (".claude/settings.json enables specitout; a project has exactly one of SpecItOut and VibeItOut").
C3: The settings' `permissions.allow` MUST be the sorted union of the existing entries, `Bash(vio:*)`, `Bash(vio-docs:*)`, `Bash(vio-policy:*)`, `Bash(sio-vault:*)`, `Bash(vio-cost:*)`, `Bash(git status:*)`, `Bash(git diff:*)`, `Bash(git log:*)`, `Bash(git show:*)` and `Bash(<first word>:*)` of the build and test commands.
C4: `vio init` MUST write a CLAUDE.md section headed `# <name> — a VibeItOut prototype` naming the code branch, the docs worktree, the vibe-change, vibe-run and vibe-answer skills, `vio commit` and the build and test commands.
C5: An existing CLAUDE.md MUST be kept, with the section appended after a blank line.
C6: `vio init` MUST add the line `.specitout/run.json` to the code branch's `.gitignore` when it is not there, keeping the existing content.
