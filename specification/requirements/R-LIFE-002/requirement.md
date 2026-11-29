---
id: R-LIFE-002
title: Design tier and shared design repository
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-1]
requires: [R-LIFE-001]
reverse_engineered: true
hash: c733d8164b16
---

C1: `sio init` MUST create a design tier when `--design yes` is given, or when `--design auto` (the default) is given and `--impl-kind` is not `library`, `cli` or `service`; with `--design no` it MUST create none.
C2: When the project has a design tier, the definition's site configuration MUST NOT keep the `design` collection.
C3: The design tier's configuration MUST name the definition as its upstream, as `"definition"` when in the same repository and as `{"tier": "definition", "repository": <relative path>}` otherwise.
C4: The specification's configuration MUST name the definition and the design as upstreams in the same way, and with a design tier MUST accept the design prefixes (`UC-`, `FL-`, `SCR-`, `DLG-`, `JR-`, `APP-`, `PAT-`, `ST-`, `UXR-`, `TOK-`, `CMP-`, `LIB-`, `UXD-`, `UXQ-`) as external prefixes.
C5: The design tier's render templates MUST stay in the plugin; `design/templates/` MUST NOT be written at init.
C6: `--design-repo <path>` MUST refuse a path whose `.specitout/docs.json` has no `design` tier, and a layout that places the design with another tier.
C7: With `--design-repo`, init MUST NOT create a design repository, and on `--apply` MUST append `{"tier": "definition", "repository": <relative path>, "name": <name>}` to the shared design tier's `upstream` unless an entry with that name exists.
C8: The `--apply` output MUST report the join under `shared_design`, with the note that the shared design cites the product's features qualified (`serves: [<name>:F-1]`).
