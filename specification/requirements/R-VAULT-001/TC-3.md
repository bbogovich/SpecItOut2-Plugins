---
id: TC-3
title: Background catch-up and environment
verifies: [C5, C6]
---

With a fake `sio-vault` whose `vectors status` reports `"embedder": "available"`: a first `session-start`
creates `~/.specitout/vectors-sync.lock` and starts the detached commands (observable in the fake's call log);
a second run within 600 s starts nothing. With `CLAUDE_ENV_FILE` pointing at an empty file, the file gains
`export SIO_VAULT_ROOT=` and `export PATH="<plugin>/bin:$PATH"`. No automated test yet.
