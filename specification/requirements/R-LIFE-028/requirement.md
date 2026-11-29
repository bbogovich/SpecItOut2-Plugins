---
id: R-LIFE-028
title: Lifecycle policies
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-4, F-LIFE-6, SRC-18]
reverse_engineered: true
hash: c17b8f2531f4
---

C1: The `change-control` policy MUST list the steps start, edit the draft, record, validate, approve and apply, each with its `sio change` command, and MUST forbid editing `base.md` or `CR-*.md` by hand.
C2: The `change-control` policy MUST name the record kinds `additive` (definition tiers only), `revision`, `correction`, `clarification`, `editorial` and `retire`.
C3: The `definition` policy MUST give the feature clause labels `G`, `C`, `AC`, `A` and `N`, use cases as `usecases/UC-n.md`, sources as `sources/SRC-n.md` cited `SRC-n#anchor`, and ingest as one batch `ING-n` through `sio source ingest`.
C4: The `conventions` policy MUST give the identifier prefixes, the clause labels per collection, the citation grammar `[Name:]ID[.label][@version]`, and the commit trailers `Spec-Ref:` and `Issue:`.
C5: The `conventions` policy MUST name the branches `work/<item>`, `issue/<n>` and `change/<issue>`.
