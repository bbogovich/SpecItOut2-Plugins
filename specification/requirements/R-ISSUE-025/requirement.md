---
id: R-ISSUE-025
title: Sync conflicts and gates on forge changes
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: 2ef0ee3999a2
source: [F-ISSUE-6, F-ISSUE-3]
requires: [R-ISSUE-024, R-ISSUE-008]
constrained_by: [A-ISSUE-9]
order: 25
reverse_engineered: true
pins: [specification@0.5.1]
---

C1: On a conflict, sync MUST keep the branch's value, leave the forge's value, record the forge's value under the issue's `conflicts`, and post on both sides a comment headed ``**Sync conflict on `<field>`.**`` with a unified diff of the local value against the remote one.
C2: Sync MUST NOT post a recorded conflict again while the forge's value is unchanged.
C3: An ordinary client write of a conflicted field, made after the conflict was recorded, MUST resolve it: the next sync pushes the written value and clears the conflict.
C4: A conflict on the close reason MUST be resolvable by closing the closed issue again with the chosen reason.
C5: Sync MUST take a forge change only if it passes the client's rules: a single-line title; exactly one lifecycle label on an open issue; a lifecycle move valid for the kind and type and allowed by R-ISSUE-008; only declared topical labels; spec references kept on an implementation issue or a diagnosed bug; a valid priority, dependency list, links and state reason.
C6: Sync MUST take `approved` (or `applied`, `verified`) set on the forge only when the forge's label event names an account that is neither the token's own login nor listed in the forge section's `agentAccounts`, and MUST refuse it when the account cannot be determined.
C7: A refused change MUST NOT be imported; sync MUST restore the forge to the branch's value and post a comment headed ``**Sync refused a change made on <backend> to `<field>`.**`` giving the reason, except under `--pull-only`, which pushes nothing.
C8: While a queue run holds an issue, sync MUST NOT take forge changes to its fields (reporting them `frozen`) and MUST still take its forge comments.
