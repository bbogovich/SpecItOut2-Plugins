---
id: R-LIFE-028
title: Lifecycle policies
status: active
version: 0.5.1
rev: 3
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-4, F-LIFE-6, SRC-18, SRC-21]
reverse_engineered: true
hash: 353de7af3cae
---

C1: The `change-control` policy MUST list the steps start, edit the draft, record, validate, approve and apply, each with its `sio change` command, and MUST forbid editing `base.md` or `CR-*.md` by hand.
C2: The `change-control` policy MUST name the record kinds `additive` (definition tiers only), `revision`, `correction`, `clarification`, `editorial` and `retire`.
C3: The `definition` policy MUST give the feature clause labels `G`, `C`, `AC`, `A` and `N`, use cases as `usecases/UC-n.md`, sources as `sources/SRC-n.md` cited `SRC-n#anchor`, and ingest as one batch `ING-n` through `sio source ingest`.
C4: The `conventions` policy MUST give the identifier prefixes, the clause labels per collection, the citation grammar `[Name:]ID[.label][@version]`, and the commit trailers `Spec-Ref:` and `Issue:`.
C5: The `conventions` policy MUST name the branches `work/<item>`, `issue/<n>` and `change/<issue>`.
C6: The `versioning` policy MUST give `patch` for wording and, in a VibeItOut prototype, for corrections that bring a document in line with what is built (as built or at an audit), and `minor` for every other item added, changed in meaning or retired.
C7: Every command a shared policy gives MUST exist in each plugin that ships it; so MUST each policy topic named after `need` or `show` and each skill named in code.
C8: The shared topic `cost` MUST hold the rules on marking and recording token cost, and the shared topic `forge` the rules on choosing a forge and on forge sync; the topics `delegation` and `issues-client` MUST refer to them and not repeat them.
