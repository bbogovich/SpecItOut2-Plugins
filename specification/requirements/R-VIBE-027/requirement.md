---
id: R-VIBE-027
title: VibeItOut in OpenCode
status: active
version: 0.11.0
rev: 0
page: VIBE.1
slot: reqs
order: 27
hash: c1f8d005df24
source: [F-PLUG-7, SRC-26]
constrained_by: [A-VIBE-1, A-VIBE-3, A-PLUG-7]
requires: [R-PLUG-024, R-PLUG-025, R-VIBE-021]
---

C1: The VibeItOut plugin MUST ship `hosts/opencode/vibeitout/server.ts` and the launcher `bin/vio-opencode`, which runs the OpenCode installer (R-PLUG-023) for VibeItOut with its arguments.
C2: The adapter source shared by SpecItOut and VibeItOut MUST be kept once in the repository, the build writing each plugin's copy with its own plugin id and policy command name.
C3: The VibeItOut adapter MUST meet R-PLUG-024.C1 to R-PLUG-024.C5 and R-PLUG-025.C7, and mark topics after a completed `vio-policy need`.
C4: `vio guard --edit PATH [--cwd DIR]` MUST decide R-VIBE-021.C2 to R-VIBE-021.C4 and print and exit as `sio-policy guard` does (R-PLUG-016.C6): 0 to allow, 3 to refuse.
C5: For every edited path, the VibeItOut adapter MUST ask `vio guard` as well as the policy guard, and refuse the call when either refuses.
C6: The VibeItOut adapter MUST put the plugin's `bin/` first on the PATH of OpenCode's shell and set `CLAUDE_PLUGIN_ROOT` to the plugin root.
C7: When a session is compacted, the VibeItOut adapter MUST clear that session's policy marks.
