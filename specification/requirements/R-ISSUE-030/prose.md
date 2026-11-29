Planning is "add to queue" without starting: it locks nothing, because no run exists that could be working
on the issue. Starting is a separate act that re-checks every gate, since the issue may have moved since it
was planned. `seq` is never renumbered; the order each run is to work in is reported as `order`.

Migrated from R-ISSUE-030 of the earlier specification (SRC-17); the `research` action was not built.
