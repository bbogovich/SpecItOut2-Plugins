# Documentation sites

Every repository publishes one documentation site, built with **Zensical** (`zensical build`), which reads
the `mkdocs.yml` that `sio-docs build` generates from `site.yml` (a project may keep MkDocs with
`"generator": "mkdocs"` in `.specitout/docs.json`). **Every site has a `requirements.txt` beside its
`mkdocs.yml`** naming exactly the Python packages that site needs (Zensical, Markdown extensions), with
bounded versions; it is created with the site and updated whenever the config gains an extension or plugin
(Zensical runs only its own plugin replacements, not arbitrary MkDocs plugins). `sio-docs build` writes a
first one if it is missing; `publish-pages` refuses a site without it. A definition or specification site
is compiled from Tier A; an implementation site is written by hand, during the work it documents.

**A site with a design tier renders mockitdown** (a page-plan tier with a `screens` collection). `sio-docs build`
adds the `mockitdown` Markdown extension (`default_pack` the tier's pack, else `base`) and its `mockitdown`
fence under `pymdownx.superfences` to the generated configuration, unless the site file already mentions
`mockitdown` (it is then left as written, and `coverage` warns when its `default_pack` differs from the
tier's pack, or when `markdown_extensions` or the superfences options are written inline and must be
edited by hand). The first `requirements.txt` names `mockitdown[markdown]>=0.5,<0.6` (from PyPI, pinned to
the minor version); an existing one is never changed, and `coverage` warns when it does not name
`mockitdown`: add that line. No generated file holds a path of the machine it was built on, and no
environment variable is needed.

**Narrative pages** (`<tier>/narrative/`) are the reader's pages: front matter `title`, the tier's
version key (`spec_version` / `def_version`), `status`, `updated`, and a permanent `page_id` (e.g.
`ISSUE.4`, `OV.2`). `<!-- slot: x -->` places items, `<!-- diagram: er|components -->` generated
diagrams (`<!-- diagram: components page -->`: only the page's elements and what they use), `<!-- changes -->` the change history. A page ends with `## Revision history`; rows for
narrative edits are written by hand, rows for item changes are generated. A page holds one topic and
at most about twelve requirements; split it rather than grow it, keeping the first topic's page ID.

**Navigation** is explicit in `<tier>/site.yml` (or the repository's `site.yml` when tiers share it):
every page appears exactly once; `sio-docs check` fails on a page missing from it or an entry with no page.

**The implementation site** lives on the implementation's `docs` branch: architecture by area (each
page cites the `A-`/`M-` items it realizes and the requirements it implements, with data-flow
diagrams, key symbols, API reference, debugging), the test catalogue (`IT-n`), status, deviations and
release records. An implementation issue reaches `verified` only after a docs commit citing it.

Publish with the `publish-pages` skill: built HTML goes to the forge's pages branch, never to `main`. A
VibeItOut prototype on GitHub publishes from its `docs` branch instead: `vio init` writes
`.github/workflows/pages.yml` there (Zensical build, GitHub Pages with the Actions source).

**The implementation ledger.** Each implemented requirement has a record in the implementation
site, `ledger/<R-ID>.md`: the requirement version processed, the date, the status (in-progress,
implemented, partial, removed), the issue, the change in the code, and links to the site pages it
affects. Write it only with `sio-docs ledger record` — `--status in-progress` when work starts, then
`implemented` with `--summary` and `--pages` when it is done; never edit it. Pending work is computed:
`sio-docs ledger status --pending` lists outdated and unstarted requirements, and
`sio-docs ledger diff <R-ID>` gives the clauses to apply since the recorded version — read that, not the
codebase, to find what changed. `sio-docs ledger page` regenerates `requirements-status.md`.

