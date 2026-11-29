---
id: R-LIFE-027
title: Publishing the documentation site
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-11, SRC-17]
reverse_engineered: true
hash: b2834729b33d
---

C1: `publish_pages.sh [--if-changed] [options]` MUST run from the repository's top level and MUST refuse, with exit 2, a site without `requirements.txt` beside `mkdocs.yml`.
C2: The forge MUST be read from `$PAGES_FORGE`, then the `forge` of `.specitout/sdd.json`, then the same file on the remote default branch, then the origin URL (`github.com` meaning `github`).
C3: The pages branch MUST be `gh-pages` for `github` and `pages` for `gitea` or `forgejo`; an unknown or undetermined forge MUST exit 2.
C4: With `--if-changed`, the script MUST publish nothing when the pages branch's last commit says `Deployed <sha> with …` and `docs`, `mkdocs.yml` and `requirements.txt` are unchanged and clean since that commit.
C5: When `requirements.txt` names `zensical`, the script MUST run `zensical build --clean` (from `$ZENSICAL`, `.venv/bin/zensical` or the PATH), add `site/.nojekyll`, write the site as one parentless commit `Deployed <short sha> with Zensical` through a private index, and force-push it to the pages branch.
C6: Otherwise it MUST run `mkdocs gh-deploy --force --remote-branch <branch>` (from `$MKDOCS`, `.venv/bin/mkdocs` or the PATH), warning when the site source has uncommitted changes.
C7: A missing builder MUST exit 2 with the install command.
