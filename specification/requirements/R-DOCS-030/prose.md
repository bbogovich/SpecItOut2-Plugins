A screen nobody has drawn used to pass every check (issue #6): `check_mockup` in `sio_pages.py` validated a
mockup's tags and callouts when there was one, and said nothing when there was none. The developer decided that
every screen and dialog has a mockup or a one-line exemption, and that a screen with neither is a check error.

What counts as a mockup is what the site shows as one, so the check and `{{mockup}}` can never disagree. A
mockitdown block pasted into the prose is not a mockup: it carries no `.id` tags the check can compare with
the `E` clauses. The exemption follows the form features already use for a design they do not need,
`design: none — <reason>`.

The error applies only once the tier names its pack (R-DOCS-031 names it). Until then the same finding is a
coverage warning, so design tiers made before this change keep building; naming the pack is the migration
step, and `vio-docs mockups pack` refuses it while screens still lack both.
