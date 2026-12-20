---
id: F-VAULT-5.CR-1
target: F-VAULT-5
kind: revision
version: 0.9.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: a7503caa554a
to: 5ac5878c9e8c
---

## Clauses

@ C8 edit
~ A capture without [-keywords-]{+keywords, or with a project id as a keyword,+} is [-warned about, and-]{+refused;+} its project is taken from the {+notes it links to, else from the +}working [-directory when not given.-]{+directory.+}
@ AC5 insert after A1
+ `sio-vault capture "T" --body B --link "<note>:relates-to:0.4"` without keywords exits 2 and creates no file.

## Files

(none)
