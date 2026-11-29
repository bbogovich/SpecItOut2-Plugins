**Problem.** Forge numbers are assigned by the forge and shared with pull requests, so moving issues later
can break every `#n` reference; and an agent that silently switched a project to a forge would make a
decision that is the developer's.

**Change.** The client detects the forge the remote points at but never acts on it alone: it asks
(through the skills), then migrates with the same numbers or refuses (ADR-ISSUE-4).

Partly migrated from F-FORG-1 of the earlier definition (SRC-18).
