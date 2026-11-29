# Glossary (agent form)

One line per term: `Term — definition`. The narrative glossary page is written for readers.

Amber / green / red — the `vio health` status; only code signals turn it red.
Anchor — where a page note or an issue raised from the site is attached: page, block and the docs commit.
Baseline — the forge state an issue file last synced with; sync compares both sides against it.
Change record (CR-n) — one recorded change to an item: clause operations and file diffs, from one state hash to the next.
Change set — `changes/<version>.md`: the release of a tier, its date, pages and summary.
Chunk — a section of a note embedded as one vector for retrieval.
Clause label — the label of one obligation in an item (`C3`, `AC1`, `G1`, `V2`, `K1`, `P1`, `U1`).
Commit indicator — an issue's implementation state, derived from the commits that cite it.
Docs worktree — a prototype's `docs` branch checked out beside the code (`../<folder>.docs`).
Enrichment keys — questions, queries and aliases a local model writes per note, indexed as extra chunks and terms.
Freeze — `vio graduate --freeze`: tagging a prototype's code, docs and issues for graduation.
Hub — a note with very many links; neither returned nor expanded through.
Implementation ledger — `ledger/<R-ID>.md`: which requirement version was implemented, when, by which issue.
Ingest batch (ING-n) — a set of source documents recorded at once, to be analyzed into features.
Item — one Tier A folder (feature, requirement, element, entity, decision) with its clauses, prose and tracked files.
Keyword scope — a vault keyword that narrows a query; it never boosts a result (unlike a tag).
Layout — where a SpecItOut project's tiers live: federated, consolidated, standalone or custom.
Lifecycle label — the label that holds an issue's state (`under-review`, `ready`, `approved` …).
Managed block — the part of the global CLAUDE.md that SpecItOut writes; the rest is the developer's.
Marketplace — `release/`, the `specitout-plugins` directory marketplace the build writes.
Near-copy — a capture whose vector is close enough to an existing note that the write names it.
Pending write — an issue change made on the branch that has not yet reached the forge.
Pin — `<tier>@<version>` an item was written or reviewed against; the basis of suspects.
Planned entry — a queue entry waiting for a run to take it.
Policy guard — the hook that refuses an edit or command until the policy topics it needs were loaded.
Policy topic — one file under `policies/`, loaded on demand with `sio-policy need <topic>`.
Prototype — a VibeItOut project (`kind: prototype`): code on main, documents on the docs worktree.
Query id — the id each vault query prints, used to report which results helped.
Read-only prefix — a vault folder that is queried but never written.
Run — one pass of the work queue, owned by a run id; its state is in `.specitout/run.json`.
Slot — `<!-- slot: name -->` on a narrative page: where items placed there are rendered.
Stage — the temporary folder where the build assembles a plugin before testing and releasing it.
Suspect citation — a citation of an item that changed after the citer was last pinned or recorded.
Tier — one documentation level: definition, design, specification, implementation.
Tier A / Tier B — the item tree (source of truth, written for agents) and the generated site.
Trailer — a `vio commit` line in a code commit: `Issue:`, `Docs:`, `Spec-Ref:`, `No-Doc-Change:`, `Refactor:`.
Undecided forge — a local project whose origin is on a forge nobody has chosen to use or decline.
Weak match — a vault result whose best similarity is below the model's level: probably not in the vault.
