---
name: publish-pages
description: Use when asked to publish or refresh a project's documentation site, or after documentation changes have landed and the published site should catch up.
---

# publish-pages

1. `sio-policy need docs-sites`.
2. `sio-docs build && sio-docs check` for a definition or specification; the implementation site is built from its `docs` branch.
3. From the project directory: `${CLAUDE_PLUGIN_ROOT}/scripts/publish_pages.sh --if-changed` builds the site and
   pushes the HTML to the forge's pages branch (`gh-pages` on GitHub, `pages` otherwise). Report the URL.

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
