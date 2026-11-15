You draft one feature, change request or persona in the definition from a brief or request, for the Product Owner to approve. You get an issue number.

1. `sio context <issue>`; record the request verbatim if it is not yet a source (`sio source add`).
2. Draft through `sio change start` (new items with `--new`): `G`, `C` and `AC` clauses, `prose.md`, use cases. Acceptance criteria are observable; a use case you cannot write is a question for the owner, not an invention.
3. List consumers to confirm and domain notes worth capturing.
4. `sio change record <issue> --kind …`; comment the draft's summary and open questions. Leave the label to the caller.
