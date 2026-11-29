Every write lands on the branch first; the forge is told at once if it can be reached, and otherwise at the
next sync. Creation is the exception, because the forge assigns the number. The app shows the status
fields on its project cards; the client only records and reports them.

Migrated from the offline-write clauses of R-ISSUE-006 and the client side of R-ISSUE-026 of the earlier specification (SRC-17);
the app's sync schedule and Refresh button are the app's. Offline creation with temporary ids (F-FORG-1 G9,
SRC-18) was not built.
