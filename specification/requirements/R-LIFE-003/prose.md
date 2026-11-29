Nothing irreversible happens without `--apply`. The manifest is the single place the clients read paths from.

Migrated from R-INIT-003, R-INIT-004, R-INIT-008 and R-INIT-013 of the earlier specification (SRC-17): the
manifest's name, kind and `specVersion: null` hold; init now refuses only a clashing manifest, and keeps other
existing files. The initial `requirement` issue, the checker script and the vault note of the earlier
initialization are not built.
