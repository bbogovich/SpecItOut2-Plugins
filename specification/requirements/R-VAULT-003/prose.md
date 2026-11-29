Skills and agents branch on the payload, so stdout must parse as JSON every time, errors included. A write
command that silently ignored a mistyped flag (`--keyword` for `--keywords`) once wrote notes no scoped query
could find; every write command now refuses an undefined flag before it writes.

Migrated from R-VAULT-002 and, in part, R-VAULT-026 of the earlier specification (SRC-17). As built, the
launchers run the plugin's bundled package, not a `dist/current` build, and find `python3` on the `PATH`.
