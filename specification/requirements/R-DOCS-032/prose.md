The site could not render a mockup at all: neither the definition `site.yml` template nor the generated
`requirements.txt` knew mockitdown (issue #6). The extension is added when `mkdocs.yml` is generated rather
than written into `site.yml` templates, so existing sites gain it at their next build and its pack follows
the design tier's configuration (one place, R-DOCS-030.C1). A site that configures mockitdown itself keeps
its own settings.

mockitdown is the developer's MIT project and is on PyPI (0.1.0 to 0.5.0 when checked), so the site names it like any
package, pinned to the minor version: `mockitdown[markdown]>=0.5,<0.6`. The first decision on issue #6 assumed it was not on PyPI and used a
source variable and the developer's checkout; the developer corrected that (SRC-25). The line holds no machine path.

`requirements.txt` is never overwritten once written, so an existing site is told what line to add.

The extension and fence are added by editing the site file's lines, so comments and every other setting stay as written. A file whose extensions are written as an inline list is not edited (C7): the developer adds the two entries.
