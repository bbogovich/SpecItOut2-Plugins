---
name: sdd-define
description: Use when a feature, change request or persona must be drafted in a definition project, or source documents ingested: brief to feature with acceptance criteria and use cases, for the Product Owner to approve.
---

# sdd-define

1. `sio-policy need definition change-control issues-client`.
2. Documents to ingest: `sio source ingest --file F… --title T --issue <n>` (one `ING-n` batch); delegate
   `ingest-analyst` with the batch; the owner accepts or rejects each candidate, and each accepted
   feature or change request continues below.
3. Delegate `definition-author` with the issue number: it records the request as a source, drafts and
   records the change, and comments open questions.
4. Delegate `definition-reviewer` with the issue; on a failure, back to `definition-author` once.
5. Set the issue `ready` and report; the PO approves.
6. Record cost (`sio-cost mark` / `sio-cost record`, policy `delegation`).

Agents: start `definition-author`, `definition-reviewer`, `ingest-analyst` with the model `sio-delegate model <agent>` returns, passed as the Agent tool's `model` (overrides: `models` in ~/.claude/specitout.json).

Tools: `sio`, `sio-docs` and `sio-policy` are the plugin's `bin/` commands; `sio-vault` and `vault-policy` come from the VaultItOut plugin (on the PATH while SpecItOut is enabled; otherwise `${CLAUDE_PLUGIN_ROOT}/bin/<name>`).
