---
id: R-VAULT-001
title: Session-start context and the end-of-turn nudge
status: active
version: 0.2.0
rev: 0
page: VAULT.1
slot: reqs
order: 1
source: [F-VAULT-1]
constrained_by: [A-VAULT-7]
reverse_engineered: true
hash: 867807363306
---

C1: The session-start hook (`SIO-Vault/scripts/vault_hook.py session-start`) MUST print one JSON object whose `hookSpecificOutput.additionalContext` holds, in order, the vault state text, the rule to use only this vault through `sio-vault`, and the full text of `policies/vault-retrieval.md` and `policies/vault-capture.md`.
C2: The state text MUST begin `Vault `<vault>`: <nodes> notes, <edges> links (<typed_edges> typed), indexed <date>.`, from `sio-vault stats`, with `<vault>` read from `vault` in `~/.claude/specitout.json`.
C3: When `sio-vault stats` fails, takes more than 8 seconds or prints no JSON, the state text MUST say the vault is `UNAVAILABLE (sio-vault did not respond)` and tell the agent to say so rather than skip vault-first retrieval.
C4: The state text MUST continue with the vector state from `sio-vault vectors status`: `Vector retrieval: off (full-text only) — <reason>` naming `scripts/setup_embedder.sh`, or `Vector retrieval: on (<chunks> chunks, <model>…)` followed by the enrichment-key counts from `sio-vault enrich status`.
C5: When the embedder is available and the lock `~/.specitout/vectors-sync.lock` is older than 600 seconds or absent, the session-start hook MUST refresh the lock and start, detached and without waiting, `sio-vault vectors sync --quiet` followed by `sio-vault enrich --auto --quiet --limit 40`.
C6: When `CLAUDE_ENV_FILE` is set, the session-start hook MUST append to it exports of `SIO_VAULT_ROOT` (the plugin root) and of `PATH` with the plugin's `bin/` first.
C7: The stop hook (`vault_hook.py stop`) MUST print `{"systemMessage": …}` naming `sio-vault log "<outcome>" --tags <project>` only when `sio-vault session-check` reports notes captured today and `ok` false, and MUST print nothing otherwise.
C8: Every hook mode MUST read and ignore its standard input, exit 0 and never raise, whatever fails; an unknown mode MUST print nothing.
C9: `vault_hook.py context` MUST print the state text and the use rule as plain text, without the policies, for a host that loads the policies itself.
C10: `SIO-Vault/hooks/hooks.json` MUST register the session-start and stop handlers, each with a timeout of 15 seconds.
