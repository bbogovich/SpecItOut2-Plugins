---
id: SRC-24
title: "Design tier: every screen has a mockup or a stated exemption (issue #6 decisions)"
recorded: 2026-12-19
---

> Prompt, 2026-12-19 (the developer's decisions on issue #6, relayed by the session as its comment 1): "1. Every screen and dialog in a design tier has a mockup or a stated exemption (one-line reason). A screen with neither is a check error, counted in coverage and health. 2. A screen with neither refuses ready and enqueue for issues that cite it; the refusal names the screens. 3. The mockup pack is named in the design tier's configuration, not in sdd.json. 4. Generated sites with a design tier list the mockitdown package (the developer's own MIT project, not on PyPI) in requirements.txt, installed from the developer's checkout."
>
> Issue #6 (reported by the HackCAD session, 2026-12-14): "Observed (VibeItOut proposal.40): 131 SCR-/DLG- items, 0 mockups; two design releases, 144 issues queued, `vio-docs check` OK, coverage silent. The developer found it by reading the site."
