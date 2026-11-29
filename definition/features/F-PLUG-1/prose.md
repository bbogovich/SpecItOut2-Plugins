**Problem.** Three plugins share most of their code, and Claude Code caches an installed plugin by its
version: a plugin rebuilt with new contents under an old version never reaches anyone who installed it.

**Change.** One build stages, tests, validates and releases all three together. A release is a folder per
version under the git-ignored `release/`, which is also the marketplace; a release that already exists is kept
only when it is byte-identical.

Migrated from R-INST-005 of the earlier specification (SRC-17): its versioning rule (a build refuses a plugin
whose contents differ under the same version) holds as built; its single-plugin and per-user-scope wording does
not (there are now three plugins, SpecItOut and VibeItOut enabled per project).
