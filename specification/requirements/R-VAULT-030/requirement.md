---
id: R-VAULT-030
title: "Retrieval changes are measured: proposals and the evaluation harness"
status: active
version: 0.10.0
rev: 1
page: VAULT.1
slot: reqs
order: 30
source: [F-VAULT-8]
constrained_by: [A-VAULT-6]
reverse_engineered: true
hash: 4f7e60cee6f3
pins: [specification@0.7.1]
---

C1: `sio-vault proposals add --title T --proposal P [--area A] [--evidence E]… [--query-id ID]… [--impact high|medium|low] [--id ID]` MUST append a `proposed` event with the next id `VP-<n>` to `<analysisDir>/proposals.jsonl` (default `~/.specitout/analysis`), or, when a proposal with that id or the same title (ignoring case and punctuation) exists, a `seen` event that aggregates into it (`status: "aggregated"`, `raised` incremented); an unknown area MUST become `other`.
C2: `proposals status <ID> --set open|accepted|rejected|done [--note N]` MUST record a status change, refusing an unknown status or id; `proposals assess --summary S [--queries N] [--useful N] [--weak N] [--source app|agent|eval]` MUST record one assessment run.
C3: `proposals list [--status S] [--area A]`, `proposals show <ID>` and `proposals runs [--limit N]` MUST fold the ledger into the current proposals (open first, then by times raised), one proposal with its history, and the latest assessments (default 20).
C4: The ledger MUST be a file apart from the index, so a rebuilt index never loses it.
C5: A change to retrieval or its defaults MUST be measured with the harness in `runtime/eval/` before it is adopted: `make_dataset.py` builds the question set with a local model from sampled notes, `run_eval.py retrieval` reports hit@1, hit@5, MRR@10, whether the target is in a default `context` answer, answer size and latency per method, `run_eval.py capture` measures the near-copy check, `bootstrap.py` compares two runs by paired bootstrap, and `calibrate_thresholds.py --write` stores an index's vector thresholds.
C6: The harness MUST run its queries with `VG_LOG_ENABLED=0`, so evaluation never enters the logs curation reads, and keep its data outside the repository (default `~/.specitout/eval`).
C7: `runtime/eval/make_baseline.py [--days N] [--out FILE]` MUST freeze from the query log a labelled set: each query whose feedback names a useful note (label `useful`, with those notes) or reports it `--absent` (label `absent`), leaving out test and compare actors, with its text, command and options, written to `<evalDir>/baseline-<date>.jsonl`; it MUST NOT overwrite an existing file.
C8: `runtime/eval/run_eval.py replay <set> [--out FILE] [--compare EARLIER]` MUST re-run each query of a set with its recorded command and options, as actor `agent:compare` and with `VG_LOG_ENABLED=0`, and MUST report top-1 useful and recall@3 over the `useful` queries, the weak flag's precision and recall with `absent` as the positive label, and one row per query; `--compare` MUST report each figure's change against an earlier report.
C9: A change to ranking, fusion or the weak-match signal MUST be adopted only when a replay of the current baseline set shows top-1 useful no lower than before it, both reports recorded on its issue.
