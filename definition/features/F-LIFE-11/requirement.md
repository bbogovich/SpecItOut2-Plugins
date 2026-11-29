---
id: F-LIFE-11
title: Publish a documentation site
status: active
version: 0.2.0
rev: 0
page: FEAT.LIFE
slot: features
order: 999
source: [SRC-5, SRC-17]
reverse_engineered: true
hash: 0b0d037795fc
---

G1: A project's documentation site must be published from its built HTML to the forge's pages branch, never from the source branch.
C1: The developer publishes the site from the project directory with one script, which picks the pages branch from the forge.
C2: With `--if-changed`, nothing is published when the pages branch was built from the same site source.
AC1: On a GitHub project the site is pushed to `gh-pages`; on Gitea or Forgejo to `pages`.
AC2: A site without `requirements.txt` is refused with exit code 2.
