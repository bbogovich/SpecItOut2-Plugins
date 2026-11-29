**Problem.** Without a record per change, nobody can say which obligations changed between two versions,
and an implementation cannot tell what it still has to apply.

**Change.** Changes go through a draft and become numbered change records stating clause operations by label,
verified against content hashes, so the item's history replays exactly.

Migrated from F-FMT-1 (C3, C4) of the earlier definition (SRC-18).
