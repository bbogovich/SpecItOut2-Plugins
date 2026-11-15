# Projects without a UI: command-line tools and services

**Command-line tools.** Output is machine-readable by default: JSON (or one documented text format) on
stdout, diagnostics on stderr. Errors are `{"error": "…"}` with a non-zero exit: 1 for a failed
operation, 2 for usage. `--help` on every command; no interactive prompt when stdin is not a terminal;
no colour when stdout is not a terminal. Flags and output are the CLI's API, versioned semantically.

**Services and server backends.** Configuration from environment variables and an optional file,
validated at start with a clear error. Logs are structured (one JSON object per line) with no secrets.
A health endpoint (`/health`) and readiness separate from liveness. Shut down cleanly on SIGTERM:
stop accepting, finish in-flight work within a timeout. Data migrations are versioned, forward-only and
idempotent. Every external call has a timeout and a bounded retry. Interfaces (HTTP, gRPC, queues) are
specified as IF files in their requirements and tested against them.

**Pure libraries without a UI** follow `impl-library`; their reference application is a CLI.
