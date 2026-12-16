One script per plugin, removed from the release after it has run. SpecItOut's and VibeItOut's generate agents
and skills; SIO-Vault's bundles only the vault's part of the runtime.
The two scripts keep only what differs: the agent front-matter block and policy-loading text, the skill budgets (VibeItOut's word budgets, SpecItOut's line limit) and
the smoke tests. What they share is `shared/scripts/build_common.py`, staged into both plugins and removed from them
with the build scripts, so it is never shipped; SIO-Vault's script is standalone and takes nothing from it. Where the
plugins differ in a shared step the difference is a parameter, not a silent unification: SpecItOut's agents JSON-quote
nested front-matter lists and strings with a colon (`quote_nested`), VibeItOut's do not; VibeItOut's runtime bundle
rewrites the command names its messages quote, with a function its own script spells (`rewrite`), and leaves out `mcp` (`skip`).
