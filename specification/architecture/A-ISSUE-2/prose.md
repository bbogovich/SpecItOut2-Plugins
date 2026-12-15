The single implementation behind the CLI and the HTTP API. A write is: take the store lock, read, change,
record sync state, commit, reindex the one issue, release, push (forge projects), and report the summary.

The module is split by concern, in one direction only: `_ctx.py` (`Context` and shared helpers) is imported by
`issue_write.py` (the issue writes), which `queue_api.py` (the work queue) and `notes.py` (page notes) build on,
and `api.py` imports them all and re-exports every name, so CLI, HTTP server, migration and tests keep calling
`api.<name>`. No module imports `api`, so there is no import cycle.
