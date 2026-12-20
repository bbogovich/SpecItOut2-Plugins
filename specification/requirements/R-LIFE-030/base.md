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
<!-- file: TC-1.md -->
---
id: TC-1
title: Policies say it
verifies: [C1, C2, C3]
---

`SpecItOut/tests/test_policy_guard.py` (or a new policy test): the built `design-format` policy names `mockup: none —`, `mockups.pack`, `mockups exempt --missing` and the refusal at `ready`, lists the missing mockup under its checks, and does not contain `pip install mockitdown`; the built `docs-sites` policy names `MOCKITDOWN_SOURCE` and `mockitdown[markdown] @ ${MOCKITDOWN_SOURCE}`; the policy audit of `./build.sh` passes.
<!-- file: TC-2.md -->
---
id: TC-2
title: Skills and agents say it
verifies: [C4, C5, C6, C7]
---

`./build.sh` (`SpecItOut/scripts/build_plugin.py`): the generated `sdd-design` skill and the `ux-designer`, `ux-reviewer` and `design-triager` agents contain the obligations of C4–C7 (a test asserts `mockup: none` in each of the first three and `mockitdown` in the fourth), no longer say "a mockup when one helps", and stay within their word budgets.
<!-- file: prose.md -->
SpecItOut projects with a design tier use the same library, the same check and the same issue client as
VibeItOut prototypes, and had the same gap: `ux-designer` drew "a mockup when one helps", `ux-reviewer` did
not look for a missing one, and `design-format` documented only the mockup's format (issue #6). The
policies are shared, so this requirement changes them for both plugins; the steps are SpecItOut's own.

`design-format` also told readers to `pip install mockitdown`, which fails: the package is not on PyPI.
