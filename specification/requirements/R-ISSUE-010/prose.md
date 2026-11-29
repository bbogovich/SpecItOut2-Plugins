A local project has no label list of its own, so the manifest declares one; a forge enforces its own list,
and a forge refuses labels it does not define, so the client names the fix before the forge's error would
surface. Provisioning is idempotent and never recolours what someone may have recoloured on purpose.

Migrated from R-ISSUE-010 of the earlier specification (SRC-17) and F-FORG-1 G6 of the earlier definition
(SRC-18); as built, provisioning is an explicit command, not part of the first sync.
