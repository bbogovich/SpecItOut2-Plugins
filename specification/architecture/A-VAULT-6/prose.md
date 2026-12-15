What was asked, what came back, what helped, and what the curator should do about it.

Migrated from A-VAULT-3 (telemetry writer) of the earlier specification (SRC-17), extended with the query-log
database and the ledger.

The evaluation harness (R-VAULT-030) lives in `runtime/eval/`, outside the shipped plugins. Its two staged comparison scripts share one helper module; what really differs between them (the worker source, the judge prompts and cards, `per_query`, the metric lists and the report layout) stays in each script.
