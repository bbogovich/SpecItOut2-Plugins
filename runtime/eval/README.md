# Vault retrieval and capture evaluation (R-VAULT-028)

Every change to retrieval or its defaults is measured with these before it is adopted.

| Script | Does |
|---|---|
| `make_dataset.py --db <index>` | Builds the test set with a **local LLM** (LM Studio), so whoever changes retrieval never writes the queries: for sampled notes, a 2–4 term query, a question and a *partial* question (the note's subject plus a detail it lacks), each avoiding the note's own wording; an *exact* literal token picked in code; *absent* questions about technologies no note mentions (full-text count 0); and capture drafts — *restated* (same facts, new words), *extended* (first point plus new facts) and *new* (absent topic). |
| `run_eval.py retrieval --method LABEL:PKG:DB[:off] …` | hit@1, hit@5, MRR@10 over 10 seeds, whether the target is anywhere in a default `context` answer, answer size, latency, and for absent questions the signals a caller gets (`any term`, `weak_match`, best similarity). One subprocess per method, so two package versions never share an interpreter. |
| `run_eval.py capture --pkg … --db … --baseline-pkg … --baseline-db …` | For each draft: does a title search (the policy's "check before capture") find the source note, and does the near-copy check name it, at what similarity; refusals at 0.95 and link suggestions at 0.85. |
| `perf.py` | Whole-process latency of `context`, `search` and capture with and without vectors, and catch-up cost. |

The data is derived from the private vault, so it lives outside the repository (default `~/.specitout/eval`).
Queries run with `VG_LOG_ENABLED=0`, so evaluation never enters the logs `vg curation` reads.

```bash
python3 make_dataset.py --db ~/.specitout/vault-graph.sqlite            # ~1 h with a 27B local model
python3 run_eval.py retrieval \
  --method baseline:<old checkout>/runtime:<old index>:off \
  --method coverage:runtime:<index with vectors>:off \
  --method hybrid:runtime:<index with vectors>
python3 run_eval.py capture --pkg runtime --db <index with vectors> --baseline-pkg <old>/runtime --baseline-db <old index>
```
