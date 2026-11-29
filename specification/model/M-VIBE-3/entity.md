---
id: M-VIBE-3
title: Issue commit trailers
status: active
version: 0.2.0
rev: 0
page: ARCH.VIBE
slot: entities
order: 3
reverse_engineered: true
hash: 2e53bcdbb14d
---

F1: Issue: #<n> — on both the docs commit and the code commit
F2: Docs: <sha> — on the code commit, the docs commit made by the same `vio commit`
F3: Spec-Ref: <citation> — one per spec ref, on both commits
F4: No-Doc-Change: <reason> — on a code commit with no docs commit, when `--no-doc-change` was given
F5: Refactor: yes — on a code commit made with `--refactor`
I1: A code commit's `Docs:` MUST name a commit of the docs branch.
I2: `vio health` MUST recognize issue commits by a line `Issue: #<digits>`, refactors by `Refactor: yes`, and cited changes by a line starting `Spec-Ref: `.
