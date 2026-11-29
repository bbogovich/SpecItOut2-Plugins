The branch shares no history with the code, so issue churn never appears in the code log. It is created with
git plumbing (`mktree`, `commit-tree`, `update-ref`) rather than `checkout --orphan`. The client writes only
through its own worktree, never a developer's checkout.

A write is the commit. Everything after it — the index, the push — is a cache or a notification; reporting
it as failed would invite a retry, and a retried create is a duplicate issue.

Migrated from R-ISSUE-004, R-ISSUE-005 and R-ISSUE-006 of the earlier specification (SRC-17).
