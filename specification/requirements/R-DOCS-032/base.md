---
id: R-DOCS-032
title: Sites with a design tier render mockitdown
status: active
version: 0.8.0
rev: 0
page: DOCS.1
slot: reqs
order: 32
hash: d503487cf757
source: [F-DOCS-12]
constrained_by: [A-DOCS-3]
requires: [R-DOCS-013, R-DOCS-030]
---

C1: When the project has a tier built from page plans with a `screens` collection, `build` MUST add to the generated site configuration, unless the site file already mentions `mockitdown`, the Markdown extension `mockitdown` with `default_pack: <the tier's pack, else base>`, and the custom fence `{name: mockitdown, class: mockitdown, format: !!python/name:mockitdown.fence.format, validator: !!python/name:mockitdown.fence.validate}` under `pymdownx.superfences` `custom_fences`, adding that extension when the site file has none.
C2: When the site file mentions `mockitdown`, `build` MUST leave it as written, and `coverage` MUST warn `site.yml: mockitdown default_pack <x> differs from the design tier's pack <pack>` when its `default_pack` differs from a named pack.
C3: The first `requirements.txt` written for such a site MUST end with the comment line `# mockitdown is not on PyPI: set MOCKITDOWN_SOURCE to a pip URL for it — file://<your checkout>/python, or git+https://github.com/bbogovich/mockitdown@main#subdirectory=python (policy docs-sites)` and the line `mockitdown[markdown] @ ${MOCKITDOWN_SOURCE}`.
C4: For such a site whose existing `requirements.txt` names no `mockitdown`, `build` MUST NOT change it (R-DOCS-013.C4) and `coverage` MUST warn `requirements.txt does not name mockitdown: add the line mockitdown[markdown] @ ${MOCKITDOWN_SOURCE} (policy docs-sites)`.
C5: No file `build` or `init` generates MUST contain an absolute path of the machine it runs on, nor the value of `MOCKITDOWN_SOURCE`; only pip reads the variable, when it installs the requirements.
C6: A site with no such tier MUST get neither the extension, the fence nor the requirement.
<!-- file: TC-1.md -->
---
id: TC-1
title: The extension and fence in mkdocs.yml
verifies: [C1, C2, C6]
---

`SpecItOut/tests/test_design_tier.py`: building a project with a design tier naming `swiftui` gives an `mkdocs.yml` with `- mockitdown:` and `default_pack: swiftui`, and a `mockitdown` entry beside the existing `mermaid` fence; with no pack, `default_pack: base`; a `site.yml` that configures mockitdown itself (`default_pack: fluent`) is copied as written and `coverage` warns about the difference; a project without a design tier has no `mockitdown` in `mkdocs.yml`.
<!-- file: TC-2.md -->
---
id: TC-2
title: requirements.txt and machine paths
verifies: [C3, C4, C5]
---

`SpecItOut/tests/test_design_tier.py`: the first `requirements.txt` of a design-tier site ends with the comment and `mockitdown[markdown] @ ${MOCKITDOWN_SOURCE}`; with `MOCKITDOWN_SOURCE=file:///tmp/x/python` and `HOME` set in the environment of `build`, neither value nor the project's absolute path appears in `mkdocs.yml`, `requirements.txt` or any other generated file; an existing `requirements.txt` without mockitdown is left byte-for-byte unchanged and `coverage` prints the warning of C4.
<!-- file: TC-M1.md -->
---
id: TC-M1
title: pip installs from the checkout
verifies: [C3]
---

Manual: in a scratch virtual environment, `MOCKITDOWN_SOURCE=file://<mockitdown checkout>/python pip install -r requirements.txt` installs mockitdown with the `markdown` extra, and `zensical build` renders a screen's mockup in the tier's pack.
<!-- file: prose.md -->
The site could not render a mockup at all: neither the definition `site.yml` template nor the generated
`requirements.txt` knew mockitdown (issue #6). The extension is added when `mkdocs.yml` is generated rather
than written into `site.yml` templates, so existing sites gain it at their next build and its pack follows
the design tier's configuration (one place, R-DOCS-030.C1). A site that configures mockitdown itself keeps
its own settings.

mockitdown is the developer's MIT project and is not on PyPI; the developer decided sites install it from his
checkout. The plugins repository and the projects it generates are public, so the checkout's path cannot be
written into them. pip expands `${NAME}` in a requirements file from the environment, so the file names the
variable and each machine supplies the source: `MOCKITDOWN_SOURCE=file:///…/mockitdown/python` on the
developer's machine, the public repository in the hosted Pages build (R-LIFE-029). The same mechanism is how
templates already keep machine values out of generated files (`{{env}}_PORT` in the service templates).

`requirements.txt` is never overwritten once written, so an existing site is told what line to add.
