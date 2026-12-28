---
id: R-PLUG-024
title: "OpenCode adapter: edits and patches reach the guard"
status: active
version: 0.11.3
rev: 1
page: PLUG.1
slot: reqs
order: 24
hash: bce8e5322209
source: [F-PLUG-4, F-PLUG-7, SRC-26]
constrained_by: [A-PLUG-4, A-PLUG-7]
requires: [R-PLUG-016, R-PLUG-017]
---

C1: For the OpenCode tools `edit` and `write`, the OpenCode adapter MUST pass the target to the guard from the first of `path` and `filePath` that is set.
C2: For the OpenCode tool `patch`, the OpenCode adapter MUST take every path named by an `*** Add File:`, `*** Update File:`, `*** Delete File:` or `*** Move to:` line of `patchText`, and MUST refuse the whole call when the guard refuses any of them.
C3: Before it asks the guard, the OpenCode adapter MUST expand a leading `~` to the home folder and resolve a relative path against the session's working directory, which in OpenCode 2 is the location OpenCode reports to the plugin (`location.directory`), not the folder of the OpenCode process.
C4: When an `edit`, `write` or `patch` call inside a project yields no path, the OpenCode adapter MUST refuse it with a message naming the tool and the input keys it received.
C5: A refusal MUST reach OpenCode as an error raised from `execute.before` whose message is the guard's reason, and the tool MUST NOT run.
C6: The adapter's test MUST load the shipped `server.ts` with a stand-in plugin host and OpenCode 2 inputs, and MUST be skipped with a note when no JavaScript runtime that can load it is on the PATH.
