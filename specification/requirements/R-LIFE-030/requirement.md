---
id: R-LIFE-030
title: "SpecItOut design steps and shared policies: a mockup per screen"
status: active
version: 0.8.0
rev: 0
page: LIFE.1
slot: reqs
order: 30
hash: 66da4ebd52bf
source: [F-DOCS-12]
constrained_by: [A-LIFE-5]
requires: [R-LIFE-028, R-DOCS-031, R-DOCS-032]
---

C1: The shared policy `design-format` MUST say that every screen and dialog has a mockup (a `.mockitdown` file drawn in the pack the design tier's `.specitout/docs.json` names under `mockups.pack`, or an image for a screenshot or an imported design) or the exemption `mockup: none — <reason>`, that a screen with neither fails `check` once the pack is named and refuses `ready` and the queue for issues citing it, and how an existing tier migrates (`sio-docs mockups`, `mockups exempt --missing`, `mockups pack`); it MUST NOT say `pip install mockitdown`.
C2: The `Checks` section of `design-format` MUST list the missing mockup among the check errors and the stale exemption, an untagged `E` clause, a mockup in another pack and the mockup counts among the coverage warnings.
C3: The shared policy `docs-sites` MUST say that a site with a design tier loads the mockitdown extension in its generated configuration and names `mockitdown[markdown] @ ${MOCKITDOWN_SOURCE}` in `requirements.txt`, that `MOCKITDOWN_SOURCE` is a pip URL (`file://<checkout>/python` locally; the public repository in the hosted build), and that no generated file holds a machine path.
C4: The `sdd-design` skill MUST have a step requiring, for each screen or dialog the change adds or changes, a mockup in the tier's pack or an exemption with its reason, and `sio-docs check` passing before the design is recorded.
C5: The `ux-designer` agent MUST draw a mockitdown mockup in the tier's pack for each screen or dialog it adds or changes (an image only for a screenshot or an import), or write the exemption with its reason when no picture can help, and MUST NOT leave a screen with neither.
C6: The `ux-reviewer` agent MUST report as a finding a screen or dialog with neither a mockup nor an exemption, an exemption whose reason does not say why no picture helps, and an `E` clause untagged in its mockup.
C7: The `design-triager` agent's proposed revision of a screen without a mockup MUST include one, as a fenced `mockitdown` block.
