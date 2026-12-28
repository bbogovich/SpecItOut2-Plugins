The static graph cannot say which links mislead real queries; the logs can, because they record how every
expanded note was reached. App replays are left out by default: they are not agent retrieval.

Migrated from R-VAULT-022, R-VAULT-023, R-VAULT-037 and R-VAULT-047 of the earlier specification (SRC-17).
As built, the similar band is per model, and the curator's effectiveness analysis reads the query log rather
than `query_feedback` log lines.

Backend-comparison runs replay the same queries many times: on 2026-12-14 one such run was 533 of the 936 query events curation counted, and filled its zero-result and any-term lists. Left out by default, they no longer pass for real traffic (#34). An absence report that no capture followed is a finding the vault still lacks (#39).

As built (#39). Feedback, sessions and captures are in the query-log database (R-VAULT-024), not in the daily logs,
so C9 reads it, read-only; a missing database gives an empty list and is not created. Any capture in the session
within the window answers the absence, whatever its title; the `correct_absence` figure of `feedback stats` asks
for a shared word instead. A query logged without a session cannot be tied to a capture and is listed.
