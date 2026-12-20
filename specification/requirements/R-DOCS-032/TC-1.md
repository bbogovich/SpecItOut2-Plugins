---
id: TC-1
title: The extension and fence in mkdocs.yml
verifies: [C1, C2, C6, C7]
---

`SpecItOut/tests/test_design_tier.py`: building a project with a design tier naming `swiftui` gives an `mkdocs.yml` with `- mockitdown:` and `default_pack: swiftui`, and a `mockitdown` entry beside the existing `mermaid` fence; with no pack, `default_pack: base`; a `site.yml` that configures mockitdown itself (`default_pack: fluent`) is copied as written and `coverage` warns about the difference; a project without a design tier has no `mockitdown` in `mkdocs.yml`. A `site.yml` with `markdown_extensions: [admonition, pymdownx.superfences]` is left as written and `coverage` warns to add them by hand.
