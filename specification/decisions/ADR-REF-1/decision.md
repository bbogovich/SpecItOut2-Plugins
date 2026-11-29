---
id: ADR-REF-1
title: No model runs when the library is indexed
status: active
version: 0.2.0
rev: 0
page: ARCH.REF
slot: decisions
order: 1
constrains: [A-REF-1]
reverse_engineered: true
hash: 82e79ff64b35
---

D1: No model runs when the library is indexed: the build stores each book's own table of contents and section text, and the session agent reads the catalog or a table of contents and picks sections.
D2: A search returns only sections holding every term; the any-term fallback is opt-in (`--loose`).
O1: rejected: embedding every section — hours of model time for a library of a few hundred books, for a gain unmeasured on book questions
O2: rejected: an any-term fallback by default — on 120 project-work queries, 70 fell back to it and none of those answers helped
C1: consequence: a build of the whole library takes about a minute and needs no model; summaries are an optional, separately generated column.
