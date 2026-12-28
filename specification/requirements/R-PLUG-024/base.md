---
id: R-PLUG-024
title: "OpenCode adapter: edits and patches reach the guard"
status: active
version: 0.11.0
rev: 0
page: PLUG.1
slot: reqs
order: 24
hash: 69c263f435db
source: [F-PLUG-4, F-PLUG-7, SRC-26]
constrained_by: [A-PLUG-4, A-PLUG-7]
requires: [R-PLUG-016, R-PLUG-017]
---

C1: For the OpenCode tools `edit` and `write`, the OpenCode adapter MUST pass the target to the guard from the first of `path` and `filePath` that is set.
C2: For the OpenCode tool `patch`, the OpenCode adapter MUST take every path named by an `*** Add File:`, `*** Update File:`, `*** Delete File:` or `*** Move to:` line of `patchText`, and MUST refuse the whole call when the guard refuses any of them.
C3: The OpenCode adapter MUST resolve a relative path against the session's working directory before it asks the guard.
C4: When an `edit`, `write` or `patch` call inside a project yields no path, the OpenCode adapter MUST refuse it with a message naming the tool and the input keys it received.
C5: A refusal MUST reach OpenCode as an error raised from `execute.before` whose message is the guard's reason, and the tool MUST NOT run.
C6: The adapter's test MUST load the shipped `server.ts` with a stand-in plugin host and OpenCode 2 inputs, and MUST be skipped with a note when no JavaScript runtime that can load it is on the PATH.
<!-- file: TC-1.md -->
---
id: TC-1
title: Edit, write and patch inputs
verifies: [C1, C2, C3, C5, C6]
---

`SpecItOut/tests/`: the shipped `server.ts`, loaded with a stand-in host in a fixture project. `edit` and `write` of a generated page are refused with `path`, with `filePath` and with a relative path; a `patch` whose second file is a generated page, and one that moves a file onto it, are refused; the same three tools on an ordinary file whose policies are loaded are allowed. The raised message is the guard's reason.
<!-- file: TC-2.md -->
---
id: TC-2
title: An unknown input shape
verifies: [C4]
---

With the same host, `edit` with `{"target": "x"}` in a project is refused, naming `edit` and `target`; outside a project it is allowed.
<!-- file: TC-M1.md -->
---
id: TC-M1
title: A live OpenCode session
verifies: [C1, C2, C5]
---

In OpenCode 2, in a project with the adapter installed, ask for an edit, a new file and a patch of a generated page. Each call shows the guard's reason, and the file is unchanged.
<!-- file: prose.md -->
OpenCode 2 names the edited file `path`, where OpenCode 1 named it `filePath`, and its `patch` tool carries only
the patch text. The adapter read `filePath` alone, so no edit reached the guard. The guard's own tests could not
see this, because they call `policy.py` directly; C6 tests the relay.

C4 makes the next renamed argument visible at once instead of silently turning the guard off.
