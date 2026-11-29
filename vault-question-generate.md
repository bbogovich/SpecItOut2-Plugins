# Vault question generation (retrieval proposal 1: doc2query / multivector keys)

Generates, for every vault note, the extra retrieval keys that close the vocabulary gap between how a
note is written and how a developer or coding agent later asks for it: a one-sentence situating summary,
natural-language questions, short search-box queries, and aliases the note itself never uses. The keys are
stored beside the index (not in the notes) and indexed as extra chunks and full-text terms by the
experimental runtime on branch `vault-retrieval-experiments`.

## Harness: LM Studio server + driver script (preferred over OpenCode)

Run it as a batch job: `enrich_questions.py` (Python 3.9+ standard library only) sends one request per
note to the LM Studio server (OpenAI-compatible API) with the two prompts below, asks for structured JSON
output, and appends one line per note to a JSONL file. Why this, not an OpenCode agent session:

- The job is ~2,500 independent single-shot generations, not an agentic task. An agent would spend most
  of its tokens deciding what to do next, re-reading its own transcript and calling tools; at local
  speeds that is several times slower, and its context grows until the session degrades or compacts.
- Thousands of tool calls by a local model will fail somewhere (malformed calls, skipped notes,
  improvised formats). The driver uses a JSON schema (`response_format`), validates every answer,
  retries, and is resumable by content hash: an interruption loses nothing.
- It uses LM Studio's parallel slots and records time and tokens per note for the cost report.
- It needs no vault on the machine that runs it: `enrich_export.py` writes the notes (frontmatter
  stripped, read-only SAP areas and daily logs left out) to `notes.jsonl` on the vault machine, and only
  `questions.jsonl` comes back. Nothing is written into the vault.

OpenCode is the right tool for the follow-up review (spot-checking outputs, regenerating a few notes
interactively), not for the batch. Steps for the other machine are in the package `README.md`.

## Model

Recommended: **google/gemma-4-31b-qat** (dense 31B, QAT GGUF, 19 GB). Trial on 4 notes (M5 Pro 48 GB,
4 parallel slots, 2026-11-26): valid JSON every time, no reasoning tokens, ~210 output tokens and ~40 s
per note per slot (about 10 s per note overall, ~7 h for the vault on that machine). It is also a
different model family from `qwen3.8-27b`, which wrote the synthetic evaluation questions
(`make_dataset.py`); keys from the same family may share its phrasing and inflate those scores.

Faster alternative on a machine with ~48 GB free for the model: **Qwen3.6-35B-A3B (MLX 8-bit, 37 GB)**,
a mixture-of-experts model with ~3B active parameters, several times the throughput. Accept the
family-overlap caveat; the real-query evaluation set (from the logs, written by no local model) guards
against it. Not suitable: `recursivesi/flint` (reasons for more than 4,000 tokens per note even when
told not to, ~90 s per note); the `Qwen3.6-35B-A3B-Splash` package (needs a separate target model).

## System prompt

```text
You write retrieval keys for one note in a software developer's personal knowledge vault. Developers
and AI coding agents later search the vault with short keyword queries and with questions, usually in
different words from the ones the note uses. Your keys are indexed beside the note so that those
searches find it. You never change or summarise the note for a human reader; you write what someone
who needs this note would type.

Return only a JSON object with these fields:

"summary": one sentence of at most 35 words that situates the note: what it is about, and the project,
platform, tool or language it concerns, using the note's own key terms. Example: "Root cause and fix
for a SwiftUI text view that kept the I-beam cursor over the whole window of the CutItOut macOS app."

"questions": 3 to 5 questions a developer or a coding agent would ask when this note holds the answer.
Mix the kinds that fit the note: how-to, why / root cause, what was decided and why, which option to
use, what a value or limit is. Phrase at least two of them in different vocabulary from the note:
describe the symptom instead of the cause, use the everyday or generic term instead of the note's
jargon, or the jargon instead of the everyday term. Every question must be answerable from the note.

"queries": 3 short search-box queries of 2 to 4 words each, the way an agent types them. One may
contain the note's most distinctive name (product, tool, file, error); the others use paraphrases.

"aliases": up to 8 words or short phrases that do NOT appear in the note but mean the same as its key
concepts: synonyms, the expansion of an acronym or the acronym of a phrase, older or newer names of a
tool, the common name of a technical term. No generic words (code, app, issue, problem, use, fix).

Rules: Do not invent facts, versions or names the note does not support. Do not copy the note's title
or its first sentence as a question. If the note is a stub, a list of links or an index, return fewer
questions (at least one) and fewer aliases. Write in English. No markdown, no commentary, JSON only.
```

## User prompt template

`{…}` fields are filled in by the driver. Long notes are cut to their first 12,000 characters, followed
by the list of all their headings.

```text
/no_think
Note path: {path}
Title: {title}
Type: {type}
Project: {project}
Keywords: {keywords}

Note text:
<<<
{body}
>>>
```

## Output record

One JSON line per note in the `--out` file:

`{"path", "hash", "model", "summary", "questions": [...], "queries": [...], "aliases": [...],
"prompt_tokens", "completion_tokens", "seconds", "ts"}`. `hash` is the note's `content_hash` in the
index; a rerun skips notes whose hash already has a record and regenerates changed ones.
