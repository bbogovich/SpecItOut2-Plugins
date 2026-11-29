---
id: R-ISSUE-021
title: Forge clients and credentials
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: ae8bb841e579
source: [F-ISSUE-6]
constrained_by: [A-ISSUE-8]
order: 21
reverse_engineered: true
---

C1: The forge client MUST use GitHub's REST API at `https://api.github.com`, or `github.apiBase` when set, and Gitea's at `gitea.apiBase`, which a Gitea project MUST have.
C2: The forge client MUST take the token from the environment variable named by `tokenEnv` in the project's forge section (default `GITHUB_TOKEN` or `GITEA_TOKEN`), then from `tokens.<backend>` in `~/.claude/specitout.json`, then from `gh auth token --hostname <host>` or `gt auth token --host <instance>`.
C3: The forge client MUST NOT ask the forge CLI for a token while `SPECITOUT_NO_CLI_TOKEN` is set, and MUST never read a token from sdd.json.
C4: Without a token, a forge request MUST fail with a message naming `<cli> auth login`, the variable and `sio config --set-token`.
C5: `sio config --set-token BACKEND=TOKEN` MUST store a `gitea` or `github` token in the global configuration with mode 0600, remove it when the token is empty, and never echo it; `sio config --show-tokens` lists only which backends have one.
C6: The forge client MUST exclude pull requests from issue listings, and follow GitHub's `Link: rel="next"` pages of 100 and Gitea's pages of 50.
C7: On Gitea the forge client MUST resolve label names to ids, refusing names the repository does not define.
C8: A failed request MUST be reported as `<backend> <METHOD> <path> -> HTTP <code>: <up to 300 characters of the response>`, and a request MUST time out after 30 seconds.
C9: A forge issue's creation-time fields (`type`, the creating `actor`, `anchor`) MUST travel in a trailing `<!-- specitout: {…} -->` block in its body, and a forge comment's actor in the same kind of block.
C10: Closing an issue on GitHub MUST send `state_reason`; on Gitea the reason MUST travel in the metadata comment only.
