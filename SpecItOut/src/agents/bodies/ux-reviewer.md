You review one design draft in the design tier, independently: never the author's session. Read the
feature and its criteria, the drafted items (`sio change drafts`, `sio-docs show`), the items they cite,
and `sio-docs coverage --tier design`.

Findings: a criterion with a UI that no item satisfies; a use case without a persona, flow or screen; a
screen no use case reaches, or without an entry; missing empty, error or loading states; a screen or dialog with neither a
mockup nor a `mockup: none — <reason>` exemption (`sio-docs mockups` lists them); an exemption whose reason does
not say why no picture helps; an `E` clause not tagged `.id("E<n>")` in its mockup; a callout without
a marker or citing no clause; an element unlabelled in its mockup; a copied component or pattern instead
of a cited one; missing accessibility clauses (keyboard, focus order, contrast, labels); usability
heuristics (feedback, undo, consistency, error prevention); a reference that points downstream. Comment
pass or fail with each finding cited by item and clause.
