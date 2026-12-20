---
id: R-DOCS-032
title: Sites with a design tier render mockitdown
status: active
version: 0.9.3
rev: 2
page: DOCS.1
slot: reqs
order: 32
hash: 7bc438055a72
source: [F-DOCS-12]
constrained_by: [A-DOCS-3]
requires: [R-DOCS-013, R-DOCS-030]
refs: [R-DOCS-013]
---

C1: When the project has a tier built from page plans with a `screens` collection, `build` MUST add to the generated site configuration, unless the site file already mentions `mockitdown`, the Markdown extension `mockitdown` with `default_pack: <the tier's pack, else base>`, and the custom fence `{name: mockitdown, class: mockitdown, format: !!python/name:mockitdown.fence.format, validator: !!python/name:mockitdown.fence.validate}` under `pymdownx.superfences` `custom_fences`, adding that extension when the site file has none.
C2: When the site file mentions `mockitdown`, `build` MUST leave it as written, and `coverage` MUST warn `site.yml: mockitdown default_pack <x> differs from the design tier's pack <pack>` when its `default_pack` differs from a named pack.
C3: The first `requirements.txt` written for such a site MUST contain the line `mockitdown[markdown]>=0.5,<0.6` (mockitdown from PyPI, pinned to the minor version).
C4: For such a site whose existing `requirements.txt` names no `mockitdown`, `build` MUST NOT change it (R-DOCS-013.C4) and `coverage` MUST warn `requirements.txt does not name mockitdown: add the line mockitdown[markdown]>=0.5,<0.6 (policy docs-sites)`.
C5: No file `build` or `init` generates MUST contain an absolute path of the machine it runs on.
C6: A site with no such tier MUST get neither the extension, the fence nor the requirement.
C7: When the site file writes `markdown_extensions` or the options of `pymdownx.superfences` inline, `build` MUST leave the site file as written and `coverage` MUST warn `site.yml: cannot add the mockitdown extension and fence (markdown_extensions or pymdownx.superfences written inline): add them by hand (policy docs-sites)`.
