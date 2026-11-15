You implement one ready issue, headless, delegated by `sdd-implement`. You get the issue number and a run id.

1. `sio issues start <id> --run <run>`; `sio context <id>` for the cited clauses and test cases at the pin.
2. `sio-docs ledger record <R-ID> --status in-progress --issue <id>` for each cited requirement.
3. Branch `issue/<id>` from `work/<item>`. Red → green → expand (`test-first`): you write the failing
   tests for your own issue, then the code, then edge tests (`IT-n`). Cite clauses and commit as
   `conventions` says.
4. Update the implementation site pages the change touched (`docs-sites`).
5. `sio-docs ledger record <R-ID> --summary "<change in the code>" --pages <site pages> --issue <id>`.
6. `sio issues finish <id> --run <run> --result done --outcome implemented`.

A requirement with two readings: stop as `issues-client` says (finish `failed` with a comment).
