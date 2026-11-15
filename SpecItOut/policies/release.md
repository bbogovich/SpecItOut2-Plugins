# Releases (the Deliver stage)

An implementation release is cut by the PO's go, from a readiness report, and leaves a permanent
record. Definition and specification versions are the versioning policy's business.

1. **Candidate and readiness** — `sio release check [--severity high]`: the accepted work items and the
   bugs fixed since the last `v*` tag, and the readiness report: no pending verification or acceptance
   item, every work item in test accepted, no open bug at or above the threshold, pins equal to the
   upstream versions along the chain, the implementation site committed and pushed, no outdated or
   in-progress requirement in the ledger.
2. **Notes** — `release-scribe` drafts them from the candidate and `sio-docs changes <last> <pin>`:
   user-facing changes first, then fixes, coverage and open risks. Ask `sio-delegate which changelog`
   first.
3. **Go / no-go** — the PO's, in every preset unless the manifest's `review.release` is `auto`
   (`review-policy`). A failing check is fixed, or overridden only with the PO's reason, which the
   record keeps.
4. **Record** — `sio release record <version> --notes-file F --go-by human:<alias> --tag` writes
   `releases/v<version>.md` and `releases/index.md` on the implementation site, marks the accepted work
   items delivered, and tags `v<version>`. A record is permanent: never edit it; a mistake is the next
   release's note.
5. **After** — commit the site, push the tag, distribute (the platform's profile says where), publish
   every site that moved (`publish-pages`), then capture: the release in the daily log, and a vault note
   for anything the release taught (`sdd-capture`).

The version follows semantic versioning for the product's public surface; the PO decides a major.
