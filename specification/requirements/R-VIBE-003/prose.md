The manifest on main tells every client where the documents are; `docs.json` in the docs worktree tells
`vio-docs` how the tiers cite each other. Cross-tier prefixes are declared external so a citation into another
tier resolves instead of failing the check.
