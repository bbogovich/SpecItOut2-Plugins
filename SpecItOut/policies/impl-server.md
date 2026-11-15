# Production servers

Applies to every service that runs in production. It refines `impl-headless` (configuration, logs,
health, shutdown), which still applies. The baseline follows OWASP ASVS 5.0 level 2 and the OWASP
Top 10:2025.

**Allowed stacks.** Go standard library (`go-service`), ASP.NET Core on .NET LTS (`dotnet-service`) and
Rust with Axum (`rust-service`). Node.js and PHP are not allowed for production servers: Node only as a
prototype (`node-prototype-server`, replaced before production) or as the Next.js front-end tier
(`impl-web`). Python's standard-library service is for internal tools; Django is acceptable only for
admin-heavy internal services, by recorded decision.

**Transport.** TLS 1.2 or later (1.3 preferred) terminated at a reverse proxy or in-process; HSTS on every
response; plain HTTP only redirects.

**Headers.** Every response carries a restrictive Content-Security-Policy, `X-Content-Type-Options:
nosniff`, `frame-ancestors 'none'`, `Referrer-Policy`, `Cross-Origin-Opener-Policy`, and `Cache-Control:
no-store` on authenticated content. No server or framework banner.

**Identity.** Authentication through OpenID Connect / OAuth 2.1 with PKCE against an identity provider;
passkeys where offered; no home-grown password storage. Browsers get a server-side session in an
`HttpOnly; Secure; SameSite` cookie, rotated at sign-in. Native clients get access tokens of at most 15
minutes and rotating refresh tokens with reuse detection. WebSocket upgrades are authenticated.
Authorization is deny-by-default and checked on the resource for every request.

**CSRF.** Cookie-authenticated unsafe requests are checked for origin (Fetch Metadata or `Origin`) or an
antiforgery token; APIs on bearer tokens take no cookies.

**Input and output.** Every input is validated against its interface (IF) schema at the boundary and
size-limited; queries are parameterized; output is encoded for its context; error bodies are generic and
carry a request id.

**Abuse limits.** Timeouts on reads, writes, idle connections and every outbound call; maximum body and
header sizes; rate limits per client on authentication and expensive endpoints.

**Secrets.** From the environment or a secret store, never the repository, the image or a log; `.env`
is git-ignored and `.env.example` documents the variables.

**Logs.** Structured JSON with a request id; never credentials, tokens, cookies, bodies or query strings.

**Supply chain.** Lockfiles committed; the stack's vulnerability scanner in CI and before each release;
a CycloneDX SBOM attached to each release; images and SBOMs signed (Sigstore) with SLSA provenance.

**Containers.** Multi-stage builds, distroless or chiseled final image, non-root user, read-only root
filesystem, all capabilities dropped, base images pinned by digest; deploy by digest.
