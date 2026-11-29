**Context.** SpecItOut and VibeItOut share most of their clients, guard and policies, and all three bundle the
same Python runtime. Copying shared files into each plugin folder produced duplicate policies.

**Decision.** Sources once; build output only in `release/`, which is also the marketplace.

**Consequences.** A change is tested against the staged plugin, never the source folder; `release/` must be
rebuilt before a change can be tried in a session.
