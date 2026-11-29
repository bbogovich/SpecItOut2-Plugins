---
id: R-ISSUE-007
title: Loopback HTTP API
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 8c3c67f8b0e9
source: [F-ISSUE-2]
constrained_by: [A-ISSUE-12]
order: 7
reverse_engineered: true
---

C1: The issue server MUST listen on 127.0.0.1 only, on `--port` (default `issues.port`, 4722), and print one line `{"event": "listening", "url": …}` to standard output when ready.
C2: The issue server MUST take a per-launch token of at least 16 characters from `--token-stdin` (the first line of standard input) or `--token`, and exit 2 without one.
C3: The issue server MUST answer 421 when the `Host` header is not `127.0.0.1:<port>` or `localhost:<port>`.
C4: The issue server MUST answer 403 when an `Origin` header is present and is not that same loopback origin.
C5: The issue server MUST answer 401 unless `Authorization: Bearer <token>` matches the launch token, compared in constant time.
C6: The issue server MUST route `/repos/{owner}/{repo}/issues[/{n}[/comments]]`, `/labels`, `/sync`, `/notes[/{n}/promote]` and `/queue` (with `/{n}/start`, `/{n}/finish`, `/resume`, `/cancel`, `/dispatch`) to the operations of A-ISSUE-2, and answer 404 for any other path or for a repository not in the index.
C7: A write MUST require the `X-SpecItOut-Actor` header (400 without it), and `X-SpecItOut-Run` MUST identify the caller's run as `--run` does.
C8: The issue server MUST answer a refusal with 422 and `{"message": …}`, a body that is not a JSON object with 400, and an unexpected failure with 500 `internal error`.
C9: `PATCH /issues/{n}` MUST apply an edit, then a lifecycle label, then a state change, each as its own write.
C10: Started with `--token-stdin`, the issue server MUST exit when its standard input closes; on SIGTERM or SIGINT it MUST exit 0 within about two seconds.
