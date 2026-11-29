A hook fires deterministically, and a rule stated beside live counts reads as a fact about this session.
Saying "unavailable" out loud keeps an agent from silently skipping the rule. The background catch-up keeps
vectors and enrichment keys current for notes edited outside the client (in Obsidian, or synced from another
machine) without delaying the session.

Migrated from R-VAULT-001 (the injected rule and counts) and R-VAULT-024 (hooks never fail a session) of the
earlier specification (SRC-17). As built, the hook injects both policies whole, including the feedback
passage the earlier text kept out of it, and there is no session-end hook.
