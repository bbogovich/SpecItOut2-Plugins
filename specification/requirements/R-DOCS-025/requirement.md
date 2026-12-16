---
id: R-DOCS-025
title: Ledger record
status: active
version: 0.2.0
rev: 0
page: DOCS.1
slot: reqs
order: 25
hash: 05bc278a99b4
source: [F-DOCS-10]
constrained_by: [A-DOCS-1]
reverse_engineered: true
pins: [specification@0.7.1]
---

C1: The ledger commands MUST read the `ledger` block of `.specitout/docs.json` (`dir`, `spec`, `spec_tier`, `collections`, `site`, `status_page`), stopping with ``no `ledger` block in .specitout/docs.json (dir, spec, site; see P74)`` when it is absent, and read the specification tier `spec_tier` (default its first tier) of the project at `spec` (relative to the root).
C2: `ledger record ID` MUST stop with `<ID>: not a requirement of the specification at <spec>` when ID is not an item of that tier.
C3: `ledger record` MUST record `--version`, default the requirement's version as of `--at` (its newest released change at or before it), and stop with `<ID>: version <v> is newer than the specification's <v>` when that version is newer or the requirement has none.
C4: `ledger record` MUST require each comma-separated `--pages` path to exist under the site folder (`site`, default the ledger folder's parent), stopping with `page <p> does not exist under <site>`, and link it with the page's first `# ` heading as text.
C5: `ledger record` MUST accept `--status` `in-progress`, `implemented` (default), `partial` or `removed`, and require `--summary` unless the status is `in-progress` (`--summary is required: describe the change in the code`).
C6: `ledger record` MUST write `<dir>/<ID>.md` with front matter `requirement`, `title`, `status`, `version`, `date` (from `--date`, default today) and `issue` (when given), the heading `# <ID> — <title>`, the comment ``<!-- written by `sio-docs ledger record`; never edit -->`` and the table `| Version | Date | Status | Issue | Change in the code | Pages |`, the new row first and the earlier rows kept.
C7: A completing row MUST replace the newest row when that row is `in-progress` at the same version; `|` in a cell MUST be written `&#124;`.
