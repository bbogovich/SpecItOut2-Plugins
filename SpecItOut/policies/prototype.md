# The prototype workflow

New prototypes use the VibeItOut plugin (P71). This workflow remains for prototype projects
already under SpecItOut: layout `standalone` or `prototype`, review preset `prototype`, Tier A
on `main` beside the code — no gates, no reviewers, but one source of truth, IDs, versions and a queue
that outlives the session.

**One pass per request, before any code:**
1. **Source** — quote the developer's words verbatim: `sio source add --title … --text …` (SRC-n).
2. **Feature** — create or change the feature (`sio-docs new` / draft + record), citing the source.
3. **Requirements** — create or change the requirements citing the feature, with test cases.
4. **Release** — `sio-docs release` per turn (patch or minor by the versioning rules).
5. **Queue** — file implementation issues with `--spec-ref`, priority and dependencies.
6. **Build** — from the queue (`start`, `finish`), tests first; the project's tests must pass.

When building shows a requirement was wrong, revise it in the same commit as the code: the
specification never trails the code, so there is nothing to reconcile.

Mark a requirement written after the code it describes `reverse_engineered: true`. A prototype is
closed, not promoted: freeze its versions, capture its lessons, and ingest its definition and
specification as sources for a production project built under the `fast-track` preset. Promotion in
place is a recorded decision after a code-quality review, never a default.
