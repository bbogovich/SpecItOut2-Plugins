# Vault retrieval: query before you derive

The vault (`sio-vault`) is the first place to look for any fact, before deriving it, debugging, choosing an
approach, reading source to infer intent, or searching the web. A query costs about 1.7k tokens;
re-deriving costs 3–30k and may reach a different conclusion than an earlier session did.

**One scoped query first**: `sio-vault context "<2–4 distinctive terms>" --keyword <scope> --brief`, or
for project work `--project <id>`. `--brief` returns matches, sections and linked notes without the edge
list (about half the tokens); drop it only when you need the full graph.
- Pick the scope first. Project work: `--project <id>`, ids from `sio-vault projects` (the inventory is
  `Projects/projects.md`); a project is metadata, not a keyword. Topics: `--keyword`, from `KEYWORDS.md` in
  the vault root or `sio-vault keywords`, never the language alone. Several keywords are ANDed; several
  projects (comma-separated) match any of them.
- A few distinctive terms, in your own words: notes are ranked by how much of the query they cover and,
  when vectors are on, by meaning too, so paraphrase is fine. **Keep the proper noun the question is about**
  (the product, project, tool or file name: `vibeitout`, `mockitdown`, `build_vibeitout`): generic words
  alone (install, plugin, build) match across the whole vault. Retry without `--keyword` / `--project` only
  if the scoped query returned nothing.
- **Add two rephrasings** with `--also "<alt 1> | <alt 2>"`: the same need in different vocabulary (a
  synonym, the everyday word for the jargon or the reverse, the symptom instead of the cause, the
  acronym expanded). Notes are often worded differently from your query; the phrasings are fused, and
  this raised target-in-top-5 from 52% to 67% on the evaluation set (2026-11-26). Keep the proper noun in
  at least one; never guess the answer into them.
- Handoff questions ("where did the last mockitdown session leave off?") name `handoff`, `re-entry` or
  `left off`: the answer then lists the newest daily logs and notes about the subject first.
- Read the summaries; open at most the top 1–3 notes, by the section each match names
  (`sio-vault read "<path>" --section "<section>"`). `retrieval.weak_match` means even the best match is
  only loosely related: treat it as "probably not in the vault", check the summary, then derive and capture.
  Prefer `confidence: verified`, and `memory` / `decision` notes; distrust `superseded` and `wrong`. A
  researched claim (a figure, version, benchmark or quote) without a cited source is unverified: check it
  before relying on it, and add the citation or correct the note when you do.

**Expanding.** Judge each result as relevant or merely nearby, then expand from the relevant ones:
`sio-vault neighborhood <relevant…> --keyword <scope> --depth 1 --limit 10 --skip <every path seen>` (the
query prints this as `next`). Stop when answered, when a round adds nothing, or after three rounds —
then say the vault does not have it. Never widen by raising depth or limit on the first query.

**Other reads**: `sio-vault search` (no expansion), `sio-vault node`, `sio-vault path`, `sio-vault route <a> <b>` (how two areas
connect), `sio-vault recent --type decision`. Do not grep or read the vault directory directly.

When the vault lacks the answer and you work it out, it must be captured (`vault-policy vault-capture`).

## Report what you used (separate passage — may be withdrawn on its own)

Every query prints a `queryId`. After you have **read** a query's results and used them (or found you could
not), report once:

`sio-vault feedback <queryId> --question "<what you were actually trying to answer>" --useful <note> [--useful <note> …]`
— or `--none` when no returned note helped, or `--absent` when nothing helped because the vault does not
hold it yet (a capture check that came back empty — then capture it).

- Report every query whose results you read, whether or not it helped; do not report queries whose results
  you did not read.
- A note is useful only if your answer or action relied on it — not because it looked related.
- `--question` is the need behind the search in your own words (the query is only how you searched); the
  analysis judges relevance against it, so write it plainly: "How do I stop key presses being dropped in a
  fixed-timestep loop?", not "Did the vault help?" and not the query terms again (both are refused).
- `sio-vault read` of a returned note is recorded against the query automatically (opening is not relying);
  it does not replace this report.
