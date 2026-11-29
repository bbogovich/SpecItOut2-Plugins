**Problem.** Running every task on one frontier model in the active session exhausts quotas on work a smaller
model or a local one does well.

**Change.** A table of functions and a per-agent model table, both overridable in the global configuration,
and one convention for running a delegate outside the session (policy `delegation`).

Merged from F-AGNT-1 of the earlier definition (SRC-18): "model by job" and the agent contract shared by every
agent hold; the catalogue and triggers it described are now the agent registries (F-PLUG-8).
