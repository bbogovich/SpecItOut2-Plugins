# {{name}}

{{title}}. Language: {{language}}.

| | |
|---|---|
| Develop | `npm run dev` |
| Build | `{{build}}` |
| Test | `{{test}}` (pure modules in `src/lib/`, Node's built-in runner) |
| Implementation site | `../{{name}}.docs` (the `docs` branch, a worktree) |
| Specification | pinned in `.specitout/sdd.json` |

**Front end / BFF only.** Node.js is not a production API server here (policy `impl-server`): the API is
a production server template (`go-service`, `dotnet-service` or `rust-service`). Prefer a static export
(`output: 'export'` in `next.config.ts`) when no server features are needed.

**Security.**
- Authorization is checked where data is read or changed — every server action, route handler and data
  access function — never in middleware alone (CVE-2025-29927 bypassed middleware with one header).
- Keep `next`, `react` and `react-dom` patched: at least the releases fixing CVE-2025-55182 ("React2Shell",
  Next 15.5.7 / 16.0.7), and the current patch release at every deploy. `npm audit` before each release.
- Server actions are public endpoints: validate their input and authenticate the caller.
- Send a CSP (nonce-based for App Router pages) and the other security headers from `next.config.ts`
  or the reverse proxy.

Policies: {{profiles_text}} (`sio-policy show <topic>`).
