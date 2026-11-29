---
id: R-ISSUE-003
title: Command-line output contract
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: a6e676e0c793
source: [F-ISSUE-2]
constrained_by: [A-ISSUE-1]
order: 3
reverse_engineered: true
---

C1: The issue command line MUST write exactly one JSON document to standard output per invocation, and diagnostics only to standard error.
C2: The issue command line MUST exit 0 on success, 1 with `{"error": …}` when the client refuses a request or fails unexpectedly, and 2 with `{"error": "usage: …"}` for an argument error.
C3: The issue command line MUST merge the structured details an error carries (an unsupported backend, an undecided forge) into the error document.
C4: With `SIO_PRETTY` set in the environment, the issue command line MUST indent its JSON.
C5: `--body -` MUST read the body from standard input, and `--body-file F` from the file F.
C6: A write MUST take its actor from `--actor`, else `SPECITOUT_ACTOR`, and the issue client MUST refuse a missing actor or one not of the form `human:<name>` or `agent:<name>` (`<name>` in `[A-Za-z0-9._-]+`).
C7: The issue command line MUST treat a `--link` value that is not `rel:target`, and `--anchor-json` that is not valid JSON, as usage errors.
C8: The command line and the HTTP API MUST call the same issue operations (A-ISSUE-2), so that their refusals are the same.
C9: `vio` MUST pass every command that is not one of its own (`run`, `commit`, `health`, `graduate`, `init`, `env`, `context`, `change`, `handoff`, `reconcile`, `source`, `templates`) to the issue client through the prototype shim.
