# {{name}}

{{title}} — {{kind}}, {{platforms_text}}{{framework_text}}. Language: {{language}}.
Stack: Axum 0.8 on Tokio, tower-http middleware, `tracing` JSON logs; every dependency pinned with `=`.

| | |
|---|---|
| Build | `{{build}}` |
| Test | `{{test}}` |
| Run locally | `cargo run` (configuration: `.env.example`) |
| Vulnerabilities | `cargo deny check` (licences without GPL, RustSec advisories, sources — see `deny.toml`) and `cargo audit` |
| Implementation site | `../{{name}}.docs` (the `docs` branch, a worktree) |
| Specification | pinned in `.specitout/sdd.json` |

Structure, conventions and mandated practices: the policies {{profiles_text}} (`sio-policy show <topic>`).
The production-server baseline is `impl-server`; this file maps it onto this stack.

## Security baseline (OWASP Top 10:2025 / ASVS 5.0)

| Area | Here |
|---|---|
| A01 Broken access control (ASVS V8) | Deny by default; authorize every request server-side on the resource, not the route alone. |
| A02 Security misconfiguration (V13) | Security headers on every response (CSP `default-src 'none'`, HSTS, nosniff, `frame-ancestors 'none'`, Referrer-Policy, COOP); no server banner; config validated at start. |
| A03 Software supply chain (V15) | Lockfile committed; `cargo deny check` (licences without GPL, RustSec advisories, sources — see `deny.toml`) and `cargo audit`; SBOM and signed release below. |
| A04 Cryptographic failures (V11, V12) | TLS 1.2+ (1.3 preferred) at the proxy or in-process; secrets only from the environment or a secret store, never in the repository or the image. |
| A05 Injection (V1, V2) | Parameterized queries only; validate every input against its IF schema; `serde_json` for APIs; a compile-time-checked, auto-escaping template engine only if the service renders HTML. |
| A07 Authentication failures (V6, V7, V9) | See *Authentication* below. |
| A08 Integrity failures | Signed releases with provenance; no deserialization of untrusted types. |
| A09 Logging and alerting failures (V16) | One JSON line per request with a request id, method, path, status and duration — never headers, bodies, tokens or query strings. |
| A10 Mishandling of exceptional conditions | Errors return a generic body with the request id; details go to the log only. |
| CSRF | Browser callers with cookies: check `Origin`/`Sec-Fetch-Site` on unsafe methods (a small middleware, or tower-http's `csrf` feature after evaluation) plus SameSite cookies. |
| Limits and DoS | `TimeoutLayer`, `RequestBodyLimitLayer` / `DefaultBodyLimit`; rate limiting at the proxy or with a governor-style layer after a `dependencies` evaluation. |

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
2. SBOM: `cargo cyclonedx --format json` — attach it to the release.
3. Build the image, sign it and the SBOM with Sigstore (`cosign sign`, keyless), and publish SLSA
   provenance (`cosign attest` or the CI builder's provenance).
4. Deploy by digest, never by tag.

## Stack notes

- Axum is pre-1.0: upgrade deliberately, one minor at a time, re-running the full suite.
- `unsafe_code = "forbid"`; clippy denies all default lints.
