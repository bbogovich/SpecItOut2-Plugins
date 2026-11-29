The manifest `.specitout/sdd.json` is the one marker that a repository is set up for SpecItOut; its absence
means "not configured", never "no forge". `kind` decides which issue types and labels are valid
(R-ISSUE-009). A VibeItOut prototype has `kind: prototype`, which the SpecItOut client refuses; VibeItOut's
`vio` runs the same client through `VibeItOut/scripts/issues.py`, which patches project resolution to show
the prototype as an implementation project. The view never reaches the file (R-ISSUE-027.C7).

GitLab is not implemented: a GitLab project is reported as unsupported rather than read as local, which
would split its issue record in two.

Migrated from R-ISSUE-001 and R-ISSUE-022 of the earlier specification (SRC-17); GitLab support itself
(the rest of that earlier item) was not built and is dropped.
