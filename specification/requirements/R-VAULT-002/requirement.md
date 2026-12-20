---
id: R-VAULT-002
title: Policies, skills and agents
status: active
version: 0.10.0
rev: 4
page: VAULT.1
slot: reqs
order: 2
source: [F-VAULT-1, F-REF-2, SRC-21]
constrained_by: [A-VAULT-7]
reverse_engineered: true
hash: 2e188d86501c
refs: [R-REF-004]
---

C1: `vault-policy [topic…]` MUST print `SIO-Vault/policies/<topic>.md` for each topic given, both `vault-retrieval` and `vault-capture` when none is given, and MUST exit 2 naming the known topics for an unknown one.
C2: The retrieval policy MUST tell the agent to run `sio-vault context "<2–4 distinctive terms>" --keyword <scope> --brief` (or `--project <id>` for project work) before deriving a fact, debugging, choosing an approach, reading source to infer intent or searching the web.
C3: The retrieval policy MUST give the expansion procedure: judge each result, expand from the relevant ones with `sio-vault neighborhood <relevant…> --keyword <scope> --depth 1 --limit 10 --skip <every path seen>`, stop when answered, when a round adds nothing or after three rounds, and never widen the first query's depth or limit.
C4: The retrieval policy MUST hold, as separate passages that can be withdrawn on their own, the book-reference rule (R-REF-004) and the request to report each read query with `sio-vault feedback <queryId> --question … --useful <note> | --none | --absent`.
C5: The feedback passage MUST say that every query whose results were read is reported whether or not it helped, that a query whose results were not read is not reported, and that a note is useful only if the answer or action relied on it.
C6: The capture policy MUST give when to capture, the command for each kind of finding, the flags every capture carries (`--confidence`, `--keywords`, `--project` for project work, at least one `--link`), the citation rule for researched information, the `--supersedes` correction rule and the daily-log rule.
C7: Both the session-start text and the capture policy MUST tell agents to reach the vault only through `sio-vault`, never by reading, grepping or writing the vault folder directly.
C8: The skills `vault-query`, `vault-capture` and `vault-maintain` MUST defer to the policies (`vault-policy <topic>`) and to the `vault-curator` agent rather than restate them.
C9: The agents `vault-librarian`, `vault-scribe` and `vault-curator` MUST declare only the tools Bash, Read, Glob and Grep.
C10: The `vault-curator` agent MUST curate at most 20 notes per pass, MUST NOT delete a note, change a note's body or write a read-only area, and MUST list contradictions under "Needs developer decision" instead of picking a winner.
C11: The agents `vault-curator`, `vault-librarian` and `vault-scribe` MUST declare the effort `medium`, `low` and `low`.
C12: No SIO-Vault skill or agent may call a command or cite a policy that SIO-Vault does not ship, or carry a plugin version other than the one released.
C13: The policies MUST NOT state a numeric weak-match level; they MUST name `sio-vault vectors status` as where the level in effect is shown.
C14: The capture policy's check step MUST run `sio-vault search "<key phrase>" --hybrid --keyword <scope> --limit 5`.
