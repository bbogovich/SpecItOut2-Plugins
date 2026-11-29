---
id: ADR-VIBE-2
title: The docs commit first, linked by a Docs trailer
status: active
version: 0.2.0
rev: 0
page: ARCH.VIBE
slot: decisions
order: 2
reverse_engineered: true
hash: 7538294f8282
---

D1: `vio commit` commits the documents first and the code second, and the code commit names the docs commit in a `Docs:` trailer.
O1: rejected: the code first — its message could not name a documents commit that does not exist yet.
O2: rejected: one commit — code and documents are on different branches.
C1: Changed code with no changed document is refused unless a reason is given (R-VIBE-010).
C2: Every refusal comes before the first commit, so a refused call commits nothing.
