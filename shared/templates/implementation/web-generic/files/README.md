# {{name}}

{{title}}. Language: {{language}}.

| | |
|---|---|
| Serve locally | `python3 -m http.server --directory public 8000` |
| Build gate | `{{build}}` (CSP, no inline script, no HTML sinks, imports resolve) |
| Test | `{{test}}` (pure modules in `public/core/`) |
| Implementation site | `../{{name}}.docs` (the `docs` branch, a worktree) |
| Specification | pinned in `.specitout/sdd.json` |

No npm packages and no build step: `public/` is what ships. Any CDN asset needs a pinned version and
Subresource Integrity (`integrity="sha384-…" crossorigin="anonymous"`) and an entry in the CSP — prefer
copying it into `public/vendor/` after a `dependencies` evaluation.

Policies: {{profiles_text}} (`sio-policy show <topic>`).
