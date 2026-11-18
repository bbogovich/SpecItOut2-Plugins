# Vault retrieval and capture evaluation (R-VAULT-028)

Every change to retrieval or its defaults is measured with these before it is adopted.

| Script | Does |
|---|---|
| `make_dataset.py --db <index>` | Builds the test set with a **local LLM** (LM Studio), so whoever changes retrieval never writes the queries: for sampled notes, a 2–4 term query, a question and a *partial* question (the note's subject plus a detail it lacks), each avoiding the note's own wording; an *exact* literal token picked in code; *absent* questions about technologies no note mentions (full-text count 0); and capture drafts — *restated* (same facts, new words), *extended* (first point plus new facts) and *new* (absent topic). |
| `run_eval.py retrieval --method LABEL:PKG:DB[:off] …` | hit@1, hit@5, MRR@10 over 10 seeds, whether the target is anywhere in a default `context` answer, answer size, latency, and for absent questions the signals a caller gets (`any term`, `weak_match`, best similarity). One subprocess per method, so two package versions never share an interpreter. |
| `run_eval.py capture --pkg … --db … --baseline-pkg … --baseline-db …` | For each draft: does a title search (the policy's "check before capture") find the source note, and does the near-copy check name it, at what similarity; refusals at 0.95 and link suggestions at 0.85. |
| `relational_eval.py PKG IDX [n]` | The relational class: a question in note A's own words (its first line), expecting the note B that A links to with a strong typed relation in the default `context` answer — what graph expansion is for. Lookup-only sets undervalue it (2026-11-16: 3 seeds + graph 65/80 linked notes, 5 seeds 52/80). |
| `bootstrap.py rows-A.json rows-B.json [kind…]` | Paired bootstrap (10,000 resamples) of hit@1, hit@5, MRR and in-answer between two `run_eval.py` runs' per-query rows (`<data>/rows-<label>.json` — give each run its own label). A difference of 2–5 queries in 131 is usually noise; report the interval. |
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
