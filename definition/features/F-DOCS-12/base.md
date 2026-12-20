---
id: F-DOCS-12
title: Every screen has a mockup or a stated exemption
status: active
version: 0.7.0
rev: 0
page: FEAT.DOCS
slot: features
order: 12
hash: 260ef7ff20f6
source: [SRC-24]
requires: [F-DOCS-9]
---

G1: A design tier must not release and queue screens nobody has drawn: each screen and dialog shows what it looks like before it is built, or says in one line why it does not.
C1: Every screen and dialog item has a mockup (a `.mockitdown` file, an image or an older `mockup.html` in its folder) or an exemption in its front matter, `mockup: none — <reason>`.
C2: The design tier's configuration in `.specitout/docs.json` names the mockitdown design pack its mockups are drawn in, `"mockups": {"pack": "<id>"}`; new design tiers get one at init (default `base`), and the manifest `sdd.json` never names it.
C3: Once the pack is named, a screen or dialog with neither a mockup nor an exemption fails `vio-docs check` (`sio-docs check`), naming the screen; until it is named, the same finding is a warning, so existing design tiers keep building until they are migrated.
C4: `vio-docs coverage --tier design` counts the screens with a mockup, with an exemption and with neither, and `vio health` reports the screens with neither as a document signal.
C5: `vio-docs mockups` lists every screen's mockup state, `vio-docs mockups exempt` writes exemptions for many screens at once as one recorded change, and `vio-docs mockups pack <id>` names the pack, refusing while screens lack both; a tier with many undrawn screens is migrated with these, never by hand-editing each item.
C6: A generated site with a design tier renders mockitdown mockups in the named pack: its site configuration loads the mockitdown Markdown extension and fence, and its `requirements.txt` names the mockitdown package installed from a source given by the environment variable `MOCKITDOWN_SOURCE` (the developer's checkout locally, the public repository in the hosted Pages build), so no generated file holds a path of the developer's machine.
C7: The design steps of both plugins draw a mockup (or write an exemption) for each screen and dialog they add or change: VibeItOut's `vibe-change` and `vibe-plan` with `prototype-planner`, and SpecItOut's `sdd-design` with `ux-designer`; `ux-reviewer` reports a screen without either, and `design-auditor` backfills mockups for screens that lack one.
AC1: In a design tier naming `"mockups": {"pack": "swiftui"}`, a screen item with neither a mockup nor `mockup:` fails `check` with `SCR-<…>: no mockup and no exemption`; adding `mockup: none — a system dialog the app does not draw` makes it pass.
AC2: In a design tier naming no pack, `check` passes and `vio-docs coverage --tier design` warns about the same screen and that the tier names no mockup pack.
AC3: `vio-docs mockups exempt --missing --reason "…" --issue 6` on a tier of 131 screens without mockups drafts and records an exemption on each of them in one command, after which `vio-docs mockups pack swiftui` succeeds and `check` passes.
AC4: A first `requirements.txt` built for a site with a design tier contains the line `mockitdown[markdown] @ ${MOCKITDOWN_SOURCE}` and no absolute path.
<!-- file: prose.md -->
**Problem.** A design tier could release 131 screens and dialogs without a single mockup and queue 144 issues
from them, with `check` passing and coverage silent (SRC-24): the policies asked for "a mockup when one helps",
no skill step asked for one, `check` said nothing about a screen without one, and the site could not render
mockitdown at all. The gap was found only by reading the site.

**Change.** A mockup is now required, or a one-line reason why a screen has none. The design tier names the
mockitdown pack its mockups are drawn in; once it does, a screen with neither is a check error, and issues
citing it are not ready (F-ISSUE-10). A tier that names no pack keeps building with warnings: that is the
migration path for existing design tiers. A tier with many undrawn screens names its pack after one bulk
exemption, and the design audit then backfills real mockups and drops the exemptions as it goes.

mockitdown is not on PyPI; the site installs it from a source the environment names (`MOCKITDOWN_SOURCE`), so
the developer's checkout can be used locally while the generated files stay free of machine paths.
