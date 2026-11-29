---
id: R-VIBE-005
title: Pages workflow and the developer's description
status: active
version: 0.2.0
rev: 0
page: VIBE.1
slot: reqs
order: 5
source: [F-VIBE-1]
reverse_engineered: true
hash: c5c2dc697ebe
---

C1: `vio init` MUST write `.github/workflows/pages.yml` to the docs worktree when `--forge github` is given, or when `--forge` is `none` and the repository's `origin` remote URL contains `github.com:` or `github.com/`.
C2: The workflow MUST run on a push to `docs` and on `workflow_dispatch`, install `requirements.txt`, run `zensical build --clean`, and publish the `site` folder with `actions/upload-pages-artifact` and `actions/deploy-pages`.
C3: With `--description TEXT` or `--description-file F`, `vio init` MUST write `definition/sources/SRC-1.md` with the front matter `id: SRC-1`, `title: "<name>: the developer's description"` and `recorded: <today>`, and the text quoted line by line with `> `.
C4: `--description-file` MUST take precedence over `--description`.
