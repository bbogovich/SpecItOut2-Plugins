---
id: R-LIFE-004
title: Template catalogue and matching
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-2]
reverse_engineered: true
hash: 405d9513c9a6
---

C1: The template catalogue MUST hold every folder of `shared/templates/implementation/` that has a `template.json`; `common/` and `docs-site/` MUST NOT be templates.
C2: `sio templates list` MUST print, for each template, its `id`, `kind`, `platforms`, `framework`, `language`, `targets` and `status`.
C3: `sio templates show ID` MUST print the template's metadata and the list of files it renders; for an unknown ID it MUST print `{"error": "no template ID", "templates": […]}` and exit 2.
C4: `sio templates match` MUST require `--kind` (`app`, `library`, `cli`, `service` or `other`); `--kind other` MUST return only `generic`.
C5: Matching MUST consider only templates of the given kind, scoring 10 for the kind, 8 more for an equal `--framework` and excluding a template with a different framework when one is given.
C6: Given platforms, matching MUST exclude a template sharing none of them and add 3 per shared platform less 1 per template platform not asked for.
C7: Given a language, matching MUST add 4 for an equal language and subtract 4 otherwise; a `provisional` template MUST lose 1, and the template's `preference` MUST be added.
C8: Matches MUST be ordered by score, highest first, then by ID, and `generic` MUST always be last with score 0.
