The single implementation behind the CLI and the HTTP API. A write is: take the store lock, read, change,
record sync state, commit, reindex the one issue, release, push (forge projects), and report the summary.
