---
name: sdd-deliver
description: Use when a release is to be cut or shipped: candidate and readiness report, release notes, the Product Owner's go/no-go, the permanent record, tag, published sites and post-release capture.
---

# sdd-deliver

1. `sio-policy need release versioning docs-sites review-policy`.
2. `sio release check`; report each failing check and fix it (reconcile, test, publish) before notes.
3. `sio-delegate which changelog`: a delegate drafts the notes; otherwise delegate `release-scribe`
   with the candidate. The notes go to a file, for the PO.
4. Present the readiness report and the notes; the PO decides go/no-go.
5. After go: `sio release record <version> --notes-file <F> --go-by human:<po> --tag`; commit the
   site; `git push origin v<version>`; `publish-pages` for every site that moved.
6. `sdd-capture` (the release in the daily log). Record cost (`sio-cost mark` / `sio-cost record`, policy `delegation`).

Agents: start `release-scribe` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
