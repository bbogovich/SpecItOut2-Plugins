A loopback server is reachable from any web page the user visits, so binding to 127.0.0.1 is not enough:
the Host check blocks DNS rebinding, the Origin check cross-site requests, and the token everything else.
The app passes the token on standard input, because a command-line token is visible to every local user in
`ps`. The server holds no issue logic: every route calls the same operation the CLI calls.

Migrated from the client-side clauses of R-ISSUE-007 of the earlier specification (SRC-17); its app clauses
are the management app's.
