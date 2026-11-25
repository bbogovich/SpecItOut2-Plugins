# {{name}}

{{title}}. Language: {{language}}.

| | |
|---|---|
| Develop | `npm run dev` |
| Build | `{{build}}` → static files in `dist/` |
| Test | `{{test}}` (pure modules in `src/core/`, Node's built-in runner) |
| Implementation site | `../{{name}}.docs` (the `docs` branch, a worktree) |
| Specification | pinned in `.specitout/sdd.json` |

React is used here because the client requires it; components stay thin over `src/core/`. Every npm
package beyond the scaffold needs a `dependencies` evaluation; `npm audit` before each release; the
lockfile is committed and CI installs with `npm ci`. The site is static — the API lives in a production
server template (`go-service`, `dotnet-service` or `rust-service`), which also sends the CSP header.

Policies: {{profiles_text}} (`sio-policy show <topic>`).
