**Context.** VibeItOut is built from SpecItOut's sources but must be distinguishable from it in a session.

**Decision.** Rename at build, by a pattern that touches only whole command names.

**Consequences.** The runtime module stays `sio` in both; VibeItOut's build step also renames the quoted
commands in the bundled runtime's messages (R-PLUG-009.C2).
