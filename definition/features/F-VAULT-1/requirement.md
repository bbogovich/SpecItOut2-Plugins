---
id: F-VAULT-1
title: Vault-first retrieval in every session
status: active
version: 0.2.0
rev: 0
page: FEAT.VAULT
slot: features
order: 1
source: [SRC-13, SRC-12, SRC-17]
reverse_engineered: true
hash: 80276a61d453
---

G1: An agent that works a fact out in one session and forgets it by the next pays for it again in tokens and time, and may reach a different conclusion from the one an earlier session reached.
C1: Every Claude Code session with the SIO-Vault plugin enabled starts with the vault's state (notes, links, typed links, last index date, vector and enrichment coverage) and the text of both vault policies in its context, also after `/clear` and compaction.
C2: The retrieval policy tells the agent to run one scoped `sio-vault context` query before deriving a fact, debugging, choosing an approach, reading source to infer intent or searching the web, and how to expand, stop and report what it used.
C3: The capture policy tells the agent when to record a finding, which command records which kind, and how to cite sources, correct the record and keep the daily log.
C4: The agent or the developer reprints either policy with `vault-policy [vault-retrieval|vault-capture]`.
C5: Three skills (`vault-query`, `vault-capture`, `vault-maintain`) and three subagents (`vault-librarian`, `vault-scribe`, `vault-curator`) do vault work through the `sio-vault` client only, never by reading or editing the vault folder.
C6: When the client does not answer, the session is told that the vault is unavailable instead of silently going without it.
C7: At the end of a turn, the agent is reminded to write a daily-log entry when notes were captured today and the log has no entry since.
AC1: A new session's context starts with `Vault <path>: N notes, M links (K typed), indexed <date>.` followed by the text of both policies.
AC2: With the client failing, the session-start context says the vault is UNAVAILABLE and the session starts normally.
AC3: After a capture today with no daily-log entry since, the end of the turn shows one reminder naming `sio-vault log`; with the log current, nothing is shown.
A1: F-VAULT-3 and F-VAULT-5 (what the policies ask the agent to do); F-VAULT-8 (the feedback the policy asks for).
