# SpecItOut Plugins — a VibeItOut prototype

Code is on this branch (`main`). The documents (definition, specification, the implementation site) are on `docs`, checked out at
`../Plugins.docs`. Never edit them here, and never put code there.

- A request to build or change something: the `vibe-change` skill. It defines, designs, specifies and queues;
  the queue builds (`vibe-run`), one issue per clean session.
- A question the documents and the vault cannot answer: comment it on the issue, label it
  `needs-clarification`, move on. Answers: `vibe-answer`.
- Every issue ends with `vio commit <issue> --summary …`: docs first, then code.
- Build: `./build.sh` · Test: `./build.sh && (cd runtime/tests && python3 -m unittest discover -p 'test_*.py')`. Policies load on demand (`vio-policy need <topic>`).
