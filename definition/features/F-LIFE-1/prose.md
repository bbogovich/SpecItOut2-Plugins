**Problem.** Each tier lives in a repository with its own manifest, site configuration and version file; assembling
them by hand is slow and easy to get wrong.

**Change.** `sio init` places every tier according to a named layout, shows the plan as a dry run, and on
`--apply` writes the manifests, the document skeletons and the site configuration, initializes git and builds
the sites. The `sdd-init` skill runs the interview first.

Migrated from F-LIFE-4 (initialization questions) of the earlier definition (SRC-18); the layout rules
replace R-INIT-014 of the earlier specification (SRC-17).
