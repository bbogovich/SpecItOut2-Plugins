---
id: R-PLUG-014
title: Client output contract
status: active
version: 0.2.0
rev: 0
page: PLUG.1
slot: reqs
order: 14
source: [F-PLUG-3]
constrained_by: [A-PLUG-8]
reverse_engineered: true
hash: 92f104cd7410
---

C1: The client command line (`python -m specitout.sio`) MUST write exactly one JSON document to standard output per invocation, indented when `SIO_PRETTY` is set, and diagnostics only to standard error.
C2: An argument error MUST exit 2 with `{"error": "usage: <message>"}` on standard output.
C3: An `IssueError` MUST exit 1 with `{"error": <message>}` plus the error's details; any other exception MUST exit 1 with `{"error": "<type>: <message>"}`.
C4: `config --set-token BACKEND=TOKEN` MUST accept only the backends `gitea` and `github` (otherwise exit 2), store the token in the global configuration file with mode 0600, and never print the token.
C5: `config` without options MUST report the configuration path, `backends_with_tokens`, `vault` and `db`.
