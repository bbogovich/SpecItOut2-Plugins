The pack belongs to the design tier's configuration, not the manifest (decision 3 on issue #6), so the tier
carries it wherever it lives, including a design repository shared by several products. `base` is
mockitdown's own default pack, neutral between platforms; a project picks a framework pack (`swiftui`,
`fluent`, `material`, …) at init or later with `vio-docs mockups pack`. A new tier has no screens, so naming
a pack at init never fails a check.

The hosted Pages build installs the site's `requirements.txt`, which names mockitdown from PyPI
(`mockitdown[markdown]>=0.5,<0.6`, R-DOCS-032), so the workflow needs no source variable (SRC-25 corrected the first decision, which had one).
