# {{name}}

{{title}}. Language: {{language}}.

| | |
|---|---|
| Develop | `npm start` |
| Build | `{{build}}` → static files in `dist/{{lower}}/browser` |
| Test | `{{test}}` (Vitest through `ng test`) |
| Implementation site | `../{{name}}.docs` (the `docs` branch, a worktree) |
| Specification | pinned in `.specitout/sdd.json` |

Angular is used here because the client requires it. Keep components standalone and state in signals;
pure logic in `src/app/core/`. Every npm package beyond the CLI's needs a `dependencies` evaluation;
`npm audit` before each release; CI installs with `npm ci`. The API lives in a production server
template, which also serves the CSP header (Angular supports a strict CSP with `autoCsp` in angular.json).

Policies: {{profiles_text}} (`sio-policy show <topic>`).
