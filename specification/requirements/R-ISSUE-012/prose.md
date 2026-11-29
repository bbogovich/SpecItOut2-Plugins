A dependency on another project's issue is common (an implementation issue waiting on a specification
issue), and that project may not be indexed on this machine, so it is stored as written. Grouping and
waves over the dependency graph are computed by `sio plan`, outside the issue client.

Migrated from R-ISSUE-012 of the earlier specification (SRC-17); its derived groups and the earlier R-ISSUE-013
(grouped queue view) are the app's and `sio plan`'s.
