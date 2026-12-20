SpecItOut projects with a design tier use the same library, the same check and the same issue client as
VibeItOut prototypes, and had the same gap: `ux-designer` drew "a mockup when one helps", `ux-reviewer` did
not look for a missing one, and `design-format` documented only the mockup's format (issue #6). The
policies are shared, so this requirement changes them for both plugins; the steps are SpecItOut's own.

`design-format` also told readers to `pip install mockitdown`, which was thought to fail. The package is on PyPI (SRC-25); the policy now says what `requirements.txt` names, and never that the package is unavailable.
