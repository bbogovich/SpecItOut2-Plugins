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
