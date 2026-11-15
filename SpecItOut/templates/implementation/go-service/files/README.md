# {{name}}

{{title}} — {{kind}}, {{platforms_text}}{{framework_text}}. Language: {{language}}.
Stack: Go standard library: `net/http` (1.22+ pattern router), `log/slog`, no third-party modules.

| | |
|---|---|
| Build | `{{build}}` |
| Test | `{{test}}` |
| Run locally | `go run ./cmd/{{lower}}` (configuration: `.env.example`) |
| Vulnerabilities | `govulncheck ./...` (golang.org/x/vuln; run with `go run golang.org/x/vuln/cmd/govulncheck@latest ./...` — a tool, not a dependency) |
| Implementation site | `../{{name}}.docs` (the `docs` branch, a worktree) |
| Specification | pinned in `.specitout/sdd.json` |

Structure, conventions and mandated practices: the policies {{profiles_text}} (`sio-policy show <topic>`).
The production-server baseline is `impl-server`; this file maps it onto this stack.

## Security baseline (OWASP Top 10:2025 / ASVS 5.0)

| Area | Here |
|---|---|
| A01 Broken access control (ASVS V8) | Deny by default; authorize every request server-side on the resource, not the route alone. |
| A02 Security misconfiguration (V13) | Security headers on every response (CSP `default-src 'none'`, HSTS, nosniff, `frame-ancestors 'none'`, Referrer-Policy, COOP); no server banner; config validated at start. |
| A03 Software supply chain (V15) | Lockfile committed; `govulncheck ./...` (golang.org/x/vuln; run with `go run golang.org/x/vuln/cmd/govulncheck@latest ./...` — a tool, not a dependency); SBOM and signed release below. |
| A04 Cryptographic failures (V11, V12) | TLS 1.2+ (1.3 preferred) at the proxy or in-process; secrets only from the environment or a secret store, never in the repository or the image. |
| A05 Injection (V1, V2) | Parameterized queries only; validate every input against its IF schema; `encoding/json` for APIs; `html/template` (contextual escaping) only if the service renders HTML. |
| A07 Authentication failures (V6, V7, V9) | See *Authentication* below. |
| A08 Integrity failures | Signed releases with provenance; no deserialization of untrusted types. |
| A09 Logging and alerting failures (V16) | One JSON line per request with a request id, method, path, status and duration — never headers, bodies, tokens or query strings. |
| A10 Mishandling of exceptional conditions | Errors return a generic body with the request id; details go to the log only. |
| CSRF | `http.CrossOriginProtection` (Go 1.25+) rejects cross-origin unsafe requests by `Sec-Fetch-Site`/`Origin`; it is on in `server.New`. |
| Limits and DoS | `http.Server` timeouts (header, read, write, idle), `http.MaxBytesHandler`, `http.TimeoutHandler`; rate limiting at the proxy or with `golang.org/x/time/rate` after a `dependencies` evaluation. |

## Authentication

- Users sign in through OpenID Connect / OAuth 2.1 (authorization code with PKCE) against an identity
  provider; passkeys (WebAuthn) where the provider offers them. No home-grown password storage.
- Browsers: a server-side session in an `HttpOnly; Secure; SameSite=Lax` (or `Strict`) cookie; no tokens
  in `localStorage`.
- Native clients: access tokens of 15 minutes or less, refresh tokens that rotate on every use with
  reuse detection (a reused refresh token revokes the family).
- WebSocket and server-sent-event upgrades are authenticated (session cookie plus `Origin` check, or a
  short-lived ticket) before the connection is accepted.

## Container and hosting

`Dockerfile` is multi-stage: the final image is distroless, runs as a non-root user and is meant to run
with a read-only root filesystem. **Pin both base images by digest** (`@sha256:<pin>` placeholders) before
the first release. `compose.yaml` runs the service behind a TLS-terminating reverse proxy on a VPS;
PostgreSQL and Redis are included commented out, for when a requirement needs them. Copy `.env.example`
to `.env` (never committed) for local runs.

## Release

1. Tests green; the vulnerability scan in the table above is clean.
2. SBOM: `cyclonedx-gomod app -json -output sbom.cdx.json` — attach it to the release.
3. Build the image, sign it and the SBOM with Sigstore (`cosign sign`, keyless), and publish SLSA
   provenance (`cosign attest` or the CI builder's provenance).
4. Deploy by digest, never by tag.

## Stack notes

- WebSockets need one library when a requirement adds them (evaluate it under `dependencies`; check the `Origin` header and authenticate the upgrade).
- `go vet ./...` and `gofmt -l .` must be clean; the build is static (`CGO_ENABLED=0`).
