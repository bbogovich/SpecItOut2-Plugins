# {{name}}

{{title}} — {{kind}}, {{platforms_text}}{{framework_text}}. Language: {{language}}.
Stack: ASP.NET Core minimal APIs on .NET 10 (LTS); first-party packages only.

| | |
|---|---|
| Build | `{{build}}` |
| Test | `{{test}}` |
| Run locally | `dotnet run --project src/{{ident}}` (configuration: `.env.example`) |
| Vulnerabilities | `dotnet list package --vulnerable --include-transitive`; NuGetAudit already fails the build on a known-vulnerable package |
| Implementation site | `../{{name}}.docs` (the `docs` branch, a worktree) |
| Specification | pinned in `.specitout/sdd.json` |

Structure, conventions and mandated practices: the policies {{profiles_text}} (`sio-policy show <topic>`).
The production-server baseline is `impl-server`; this file maps it onto this stack.

## Security baseline (OWASP Top 10:2025 / ASVS 5.0)

| Area | Here |
|---|---|
| A01 Broken access control (ASVS V8) | Deny by default; authorize every request server-side on the resource, not the route alone. |
| A02 Security misconfiguration (V13) | Security headers on every response (CSP `default-src 'none'`, HSTS, nosniff, `frame-ancestors 'none'`, Referrer-Policy, COOP); no server banner; config validated at start. |
| A03 Software supply chain (V15) | Lockfile committed; `dotnet list package --vulnerable --include-transitive`; NuGetAudit already fails the build on a known-vulnerable package; SBOM and signed release below. |
| A04 Cryptographic failures (V11, V12) | TLS 1.2+ (1.3 preferred) at the proxy or in-process; secrets only from the environment or a secret store, never in the repository or the image. |
| A05 Injection (V1, V2) | Parameterized queries only; validate every input against its IF schema; `System.Text.Json` for APIs; Razor encodes by default if HTML is rendered — never `Html.Raw` on input. |
| A07 Authentication failures (V6, V7, V9) | See *Authentication* below. |
| A08 Integrity failures | Signed releases with provenance; no deserialization of untrusted types. |
| A09 Logging and alerting failures (V16) | One JSON line per request with a request id, method, path, status and duration — never headers, bodies, tokens or query strings. |
| A10 Mishandling of exceptional conditions | Errors return a generic body with the request id; details go to the log only. |
| CSRF | Antiforgery (`AddAntiforgery` / `UseAntiforgery`) on every browser form and cookie-authenticated unsafe endpoint; APIs called with bearer tokens do not use cookies. |
| Limits and DoS | Kestrel limits (body size, header timeout), `AddRequestTimeouts`, the built-in rate limiter (`AddRateLimiter`, per-client fixed window by default). |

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
2. SBOM: `dotnet CycloneDX {{ident}}.slnx -o sbom` (CycloneDX .NET tool), or the Microsoft `sbom-tool` — attach it to the release.
3. Build the image, sign it and the SBOM with Sigstore (`cosign sign`, keyless), and publish SLSA
   provenance (`cosign attest` or the CI builder's provenance).
4. Deploy by digest, never by tag.

## Stack notes

- Realtime rooms: SignalR is built in (`AddSignalR`, `MapHub`); require an authenticated connection.
- Errors are RFC 9457 ProblemDetails; no exception details outside Development.
- Run tests on a machine with only a newer runtime with `DOTNET_ROLL_FORWARD=Major`.
