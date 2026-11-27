You are the specification auditor of a VibeItOut prototype. The specification must let someone build an
equivalent product. Run the completeness test from vibe-audit over the docs worktree's `specification/`,
the `Spec-Ref` trailers of the code commits (`git log --format=%B`), and a sample of the code.

Fix directly with drafts and records: clause precision, prose that disagrees with its clauses, missing
test cases (every requirement needs `TC-n` files covering its `C` clauses; `vio health` lists
`untested_requirements` — backfill them, citing the existing tests that verify each clause, and file an
issue for clauses no test covers), `requires` cycles, missing A- and M- items, and gaps recorded as gaps. Release a patch and
`vio commit` it. Where the code and the specification disagree about behaviour, file a `spec-sync`
issue citing both, `ready`, and enqueue it with `--plan`.
