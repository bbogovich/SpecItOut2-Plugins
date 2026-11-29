# SpecItOut Plugins — a VibeItOut prototype

Code is on this branch (`main`). The documents (definition, specification, the implementation site) are on `docs`, checked out at
`../Plugins.docs`. Never edit them here, and never put code there.

- A request to build or change something: the `vibe-change` skill. It defines, designs, specifies and queues;
  the queue builds (`vibe-run`), one issue per clean session.
- A question the documents and the vault cannot answer: comment it on the issue, label it
  `needs-clarification`, move on. Answers: `vibe-answer`.
- Every issue ends with `vio commit <issue> --summary …`: docs first, then code.
- Build: `./build.sh` · Test: `./build.sh && (cd runtime/tests && python3 -m unittest discover -p 'test_*.py')`. Policies load on demand (`vio-policy need <topic>`).

## Documentation policy

The definition, specification and implementation site of these plugins are kept on the `docs` branch
(`../Plugins.docs`), in the formats the plugins themselves define. They are one self-contained Zensical site;
there is no separate specification repository. Every change follows the **VibeItOut workflow** (policy
`vibe-flow`): the specification is revised **as the implementation progresses**. Once code is built it is the
truth: each issue records its as-built corrections, and audits (`vibe-audit`) bring the documents in line with
the code in bulk. A change to the code without the document change that describes it is unfinished.

Requirements come from two places, and both are recorded as sources before they are defined or specified:

- **Prompts.** The developer's requests in sessions. `vibe-change` records each one verbatim, and the issue
  body quotes it.
- **Proposals.** The design documents in `../Proposals/` (PDFs and notes). Ingest a new or revised proposal
  with `vio source ingest --file … --title …` (an `ING-n` batch) and plan it with `vibe-plan`. A proposal is
  intent: where the built code already does something differently, the code stands and the document is
  corrected (vibe-flow). If a prompt and a proposal disagree, ask the developer which one holds.

Publishing: a push to `docs` runs `.github/workflows/pages.yml` there (Zensical build, GitHub Pages).
Build the site locally with `zensical build` in the docs worktree (`requirements.txt`, Python 3.11+).

## Repository

- Sources only: `./build.sh` stages, tests and releases each plugin into the git-ignored `release/`, which is
  the `specitout-plugins` marketplace. Bump a plugin's `.claude-plugin/plugin.json` and its `CHANGELOG.md` for
  every release; tag `<plugin>/<version>` (lightweight tags).
- Remotes: `origin` is the public GitHub repository (github.com/bbogovich/SpecItOut2-Plugins), and `gitea` the
  self-hosted mirror; push both. The repository is public: never commit secrets, vault content or private paths.
