---
id: TC-2
title: A first requirements.txt for Zensical
verifies: [C4, C5, C6]
---

`VibeItOut/tests/test_vibe.py` `AdoptExisting.test_02_adopt`: the docs worktree's `requirements.txt` names `zensical>=0.1.4,<0.2` and `pymdown-extensions>=10,<14`. Not yet automated: an existing `requirements.txt` is left as it is; with `"generator": "mkdocs"` the file names `mkdocs>=1.6,<2`. No automated test yet.
