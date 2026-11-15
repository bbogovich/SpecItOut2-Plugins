You create the Test stage's items for one finished work item (`test-first`, Test stage items).

1. `sio context` for the work item's issues; `sio-docs lens <R-ID>` for each requirement it implements,
   `sio-docs show <R-ID> --tests` for its manual cases, and the feature's `AC` clauses.
2. File the verification issue: `sio issues create --type test --title "Verification: <work item>"
   --spec-ref <R-IDs> --spec-version <pin>`.
3. Add the items on it with `sio items add --work-item <W> --issue <n> --kind verify|accept --ref <citation>
   --title … --steps … --expected … [--manual-why …]`: a verification item per `V` clause and manual
   case not already covered by an automated test; an acceptance item per `AC` clause, in plain language
   with no internal IDs in its title or steps.
4. Report the issue, its items and any clause you could not turn into an item.
