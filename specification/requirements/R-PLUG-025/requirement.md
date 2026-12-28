---
id: R-PLUG-025
title: Refusals that fail closed
status: active
version: 0.11.0
rev: 0
page: PLUG.1
slot: reqs
order: 25
hash: 7d9cd18eb5a0
source: [F-PLUG-4, SRC-26]
constrained_by: [A-PLUG-4, M-PLUG-2]
requires: [R-PLUG-017]
---

C1: `policy.py hook protect` MUST decide only the refusals of R-PLUG-017.C1 to R-PLUG-017.C4, without reading or writing policy marks.
C2: The plugin hooks MUST run it at PreToolUse for `Bash|Edit|Write|MultiEdit|NotebookEdit` with a 10-second timeout and `onFailure: "block"`, beside the policy hook of R-PLUG-018.C8.
C3: Inside a project, an internal error, or an event that cannot be read, MUST make `hook protect` exit 2 with `SpecItOut guard failed (<error>); the call was refused. Fix the guard, or disable the plugin to go on without it.` on standard error.
C4: When neither the event's working directory nor, for an unreadable event, the process's own lies in a project, `hook protect` MUST exit 0 and print nothing, whatever else fails.
C5: `hook protect` MUST refuse a shell command in which a simple command writes to a file protected by R-PLUG-017.C1 to R-PLUG-017.C4 through a `>`, `>>` or `>|` redirection, `tee`, `sed -i`, or as the destination of `cp` or `mv`, resolving relative paths against the working directory and a leading `cd`.
C6: `hook protect` MUST allow a shell command whose written path it cannot determine (a variable, a substitution, a script).
C7: The host-neutral `sio-policy guard` MUST apply the same refusals, C5 included, and exit 3 for them, an internal error inside a project included; the OpenCode adapter MUST refuse the call when the guard command fails to run or exits with any other code than 0.
