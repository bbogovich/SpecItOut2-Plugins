Installs are cached by version, so a released version is immutable (ADR-PLUG-5). `current` serves PATH links
such as `~/.local/bin` entries.

Migrated from R-INST-005 of the earlier specification (SRC-17): "a build MUST refuse to produce a plugin whose
contents differ from the previous build under the same version" is C3. Its clauses on a single plugin and on
`~/.claude/skills` are dropped: the code neither has one plugin nor checks those folders.
