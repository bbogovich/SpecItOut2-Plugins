---
id: R-VAULT-002
title: Policies, skills and agents
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 2
source: [F-VAULT-1, F-REF-2]
constrained_by: [A-VAULT-7]
reverse_engineered: true
hash: 5ebd3745b657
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
<!-- file: TC-1.md -->
---
id: TC-1
title: vault-policy topics
verifies: [C1]
---

`SIO-Vault/bin/vault-policy` prints the retrieval policy then the capture policy; `vault-policy vault-capture`
prints only the capture policy; `vault-policy nosuch` exits 2 and its stderr names `vault-retrieval,
vault-capture`. The launcher test `SpecItOut/tests/test_launchers.py` (section 1) runs it through a symbolic
link. No automated test yet. for the topic handling.
<!-- file: TC-2.md -->
---
id: TC-2
title: Retrieval policy content
verifies: [C2, C3, C4, C5]
---

`SIO-Vault/policies/vault-retrieval.md` contains `sio-vault context "<2–4 distinctive terms>" --keyword
<scope> --brief`, the `neighborhood … --depth 1 --limit 10 --skip` command, "after three rounds", "Never widen",
a heading `## Book references (separate passage — may be withdrawn on its own)` and a heading `## Report what
you used (separate passage — may be withdrawn on its own)` naming `--useful`, `--none`, `--absent` and
`--question`, with the three reporting rules. Checked by reading the file; No automated test yet.
<!-- file: TC-3.md -->
---
id: TC-3
title: Capture policy, skills and agents
verifies: [C6, C7, C8, C9, C10]
---

`SIO-Vault/policies/vault-capture.md` names `trouble`, `memory`, `capture`, `log`, `--confidence`,
`--keywords`, `--project`, `--link`, "Researched information needs citations", `--supersedes` and
"Daily log", and "write only through `sio-vault`". Each `SIO-Vault/skills/*/SKILL.md` names `vault-policy`;
each `SIO-Vault/agents/*.md` front matter has `tools: Bash, Read, Glob, Grep`; `vault-curator.md` contains
"at most 20 notes curated per pass", "Never delete a note", "Never change a note's body", "Never write to a
read-only area" and "Needs developer decision". Checked by reading the files; No automated test yet.
<!-- file: prose.md -->
The policies are the vault's contract with agents; the skills, agents and hook only deliver them. Keeping the
feedback request and the book-reference rule in their own passages lets either be withdrawn without
rewording the retrieval rule.

Migrated from R-VAULT-001 (C3–C6: the feedback passage), R-VAULT-023 (the bounded curator), R-VAULT-025 (the
agents' tools) and R-VAULT-030 (the iterative procedure) of the earlier specification (SRC-17). As built, the
procedure lives in the policy, and the `vault-query` skill points to it. R-NOTE-001's rule (every vault access
goes through the client) reaches agents through C7; its app-side clauses are not this plugin's.
