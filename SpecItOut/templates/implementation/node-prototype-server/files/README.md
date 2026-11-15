# {{name}} — PROTOTYPE SERVER

> **Prototype only. Do not deploy to production.** Node.js is not an allowed production server stack
> (policy `impl-server`). Before anything real depends on it, replace this server with one of the
> production templates — `go-service`, `dotnet-service` or `rust-service` — keeping the interface (IF)
> files and porting the HTTP tests' cases. `src/core.mjs` holds the logic to port.

| | |
|---|---|
| Run | `npm start` (or `node src/server.mjs`); `{{env}}_ADDR=127.0.0.1:8080` |
| Test | `{{test}}` |
| Dependencies | none — `node:http`, `node:test`, `node:crypto` only; keep it that way |
| Implementation site | `../{{name}}.docs` (the `docs` branch, a worktree) |

Policies: {{profiles_text}} (`sio-policy show <topic>`).
