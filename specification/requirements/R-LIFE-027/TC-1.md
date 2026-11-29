---
id: TC-1
title: Publishing
verifies: [C1, C2, C3, C4, C5, C6, C7]
---

No automated test yet. In a scratch repository with a bare `origin`: without `requirements.txt` the script exits 2;
with `"forge": "github"` and `zensical` named it pushes one parentless commit to `gh-pages` whose tree holds
`.nojekyll`; a second run with `--if-changed` prints `is up to date`; `PAGES_FORGE=sourcehut` exits 2.
