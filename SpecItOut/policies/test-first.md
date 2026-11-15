# Test-first implementation

**Specification test cases** are files in the requirement's folder: `TC-n.md` (automated) and
`TC-Mn.md` (manual), front matter `level` (unit · integration · ui · manual · measurement) and
`verifies: [C2, V1]`, body GIVEN / WHEN / THEN. They change with the requirement, through its records.

**Who writes which tests.** The implementer writes the failing tests for its own issue (red, then
green). The Test stage's verification and acceptance items are created by `test-planner` and written
and run by `tester`.

**Order of work for one issue**
1. **Red** — write the specification's test cases as tests and see each fail for the right reason.
2. **Green** — the least code that passes them.
3. **Expand** — edge tests the specification did not name; add to the implementation catalogue as
   `IT-n`, and propose any that should become specification test cases.
4. Code and commits cite what they implement (`trace:` comments, `Spec-Ref:` trailers: `conventions`).

Every `C` and `V` clause needs a test; a clause without one is reported (`sio coverage --gaps`), and a
project may make that a hard gate. Manual cases become verification items in the Test stage; they are
never left as habits.

**Test stage items** are written only with `sio items`, on the work item's verification issue (type
`test`): `V-<issue>.<k>`, kind `verify` (from `V` clauses and manual cases; QA or a developer decides)
or `accept` (one per `AC` clause, in plain language; the PO decides). An agent's `sio items result` is an
observation, never the decision. A failed item files a bug with `--bug`, inheriting the item's
references; the fix adds a regression item with `--replaces`. A work item is accepted
(`sio items accept`, the PO) when every acceptance item passed and every verification item passed or
was skipped. Under `full-automatic` the items are still created but block nothing.
