**Problem.** Commands reached through links lost track of their plugin, and a session in a prototype could
silently run SpecItOut's `sio` instead of VibeItOut's.

**Change.** Every launcher resolves its own links before locating the plugin. A routing script picks the
plugin by the nearest project manifest. One script checks and repairs the setup a plugin cannot carry itself.

Migrated from R-INST-001, R-INST-006 and R-INST-007 of the earlier specification (SRC-17): the single setup
check, its repair-only-when-asked behaviour and the managed global block hold as built (R-PLUG-013).
