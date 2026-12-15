# Versions, pins and handoffs

**One version per tier** (definition, specification), `major.minor.patch`, in `<tier>/VERSION`.

| Bump | When |
|---|---|
| patch | Wording only: nothing required changes |
| minor | Any item added, changed in meaning or retired; a new page |
| major | Only on a person's explicit direction, never inferred from size |
<!-- only: vibeitout -->

In a prototype a correction that brings a document in line with what is built (as built, or at an audit) is a
`patch`, whatever it changes; every other item added, changed in meaning or retired is a `minor`.
<!-- /only -->

The bump is part of the change set (`sio-docs release` stamps every pending record), never a follow-up.
An item's `version` is its last change; a record carries the version that released it.

**Pins.** A project pins only the tier directly upstream (`specVersion`, or `upstream.<name>.pin` in
the manifest) and reads anything further up at the version that pin records. A pin is the last
version reconciled, not the latest seen.

**Handoffs push.** After a release, `sio handoff --to <downstream>` files one intake issue per
changed item downstream, stamped `Upstream. <project>@<version> · <ID>`, with the clause operations.
**Reconciliation pulls**: `sio reconcile` lists what moved upstream since the pin, as a safety net
for missed handoffs. Both are dry runs until `--file`.

A downstream project behind its upstream is not in error; one that caught up without moving its pin
is, because nobody can tell the two apart.
