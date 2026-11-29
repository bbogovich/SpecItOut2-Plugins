Tokens live outside the repository because sdd.json is committed. The environment wins so a one-off run or
CI can override; the signed-in forge CLI is the last fallback, so a developer who has run `gh auth login`
needs nothing else. The REST clients use `urllib` only and are exercised against a stub forge in the tests;
the module says so (UNVERIFIED AGAINST REAL SERVERS).

Migrated from F-FORG-1 G3 and G4 of the earlier definition (SRC-18); as built, credentials are not kept in the
keychain, and there is no separate agent token.
