**Context.** SpecItOut and VibeItOut share command names; an old symlink silently ran the wrong plugin.

**Decision.** One routing wrapper for every command.

**Consequences.** VibeItOut must be installed beside SpecItOut for prototypes to work from the PATH.
