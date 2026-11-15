# Go

Applies to every Go module in an implementation project: command-line tools and services.

**Toolchain.** The `go` directive in `go.mod` names the oldest supported release a requirement needs
(1.25 or later for `http.CrossOriginProtection`); a newer toolchain builds it unchanged. `gofmt` and
`go vet ./...` are clean before every commit; `staticcheck` is welcome when installed but not required.

**Standard library first.** `net/http` with the pattern router (`GET /items/{id}`), `log/slog`,
`encoding/json`, `flag`, `html/template`, `database/sql` and `crypto/*` cover what the templates need. A
module from outside the standard library or `golang.org/x` needs the `dependencies` evaluation; `go.sum`
is committed and `go mod tidy` leaves no diff. Vendoring only when a deployment cannot reach the proxy.

**Layout.** `cmd/<name>/main.go` is the process adapter: it reads the environment, wires dependencies and
calls into `internal/`. Domain logic lives in `internal/core` (or named domain packages) with no
`net/http` import; transport lives in `internal/server` or `internal/cli`. Nothing is exported from
`internal/` by accident: export only what another package uses.

**Errors.** Errors are values: wrap with `%w`, compare with `errors.Is` / `errors.As`, and declare
sentinel errors for conditions callers branch on. `panic` only for programmer errors at start-up; never
across a package boundary. A CLI's core returns an exit code instead of calling `os.Exit`.

**Concurrency.** Every goroutine has an owner that waits for it or cancels it through a `context.Context`;
contexts are the first parameter and are never stored in structs. `go test -race ./...` runs in CI.

**Tests.** Table-driven tests beside the code (`_test.go`); `net/http/httptest` for handlers; no mocking
framework — small interfaces declared where they are consumed. `go test ./...` is the test command and
coverage is read, not gamed.

**Security.** `govulncheck ./...` (reachability-aware) before each release and in CI; builds are
reproducible with `-trimpath`, and static (`CGO_ENABLED=0`) unless a requirement needs cgo.
