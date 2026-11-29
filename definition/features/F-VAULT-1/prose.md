**Problem.** Earlier iterations had working query tools that agents did not use: the capability was never
the problem, putting the rule in front of every session was.

**Change.** A session-start hook prints the vault's live counts beside both policies, so the rule reads as a
fact about this session; a stop hook nudges for the daily log. The skills and agents only point at the
policies, so the rules live in one place.

Migrated from R-VAULT-001, R-VAULT-024, R-VAULT-025 and R-VAULT-030 of the earlier specification (SRC-17);
the earlier definition (SRC-18) had no feature for it.
