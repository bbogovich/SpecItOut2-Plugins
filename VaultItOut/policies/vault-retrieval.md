# Vault retrieval: query before you derive

The vault (`sio-vault`) is the first place to look for any fact, before deriving it, debugging, choosing an
approach, reading source to infer intent, or searching the web. A query costs about 1.7k tokens;
re-deriving costs 3–30k and may reach a different conclusion than an earlier session did.

**One scoped query first**: `sio-vault context "<2–4 distinctive terms>" --keyword <scope>`.
- Pick the scope first, from `KEYWORDS.md` in the vault root or `sio-vault keywords`; for project work use
  the project's keyword, not the language. Several keywords are ANDed.
- Few distinctive terms, not the question: every term must match, so a long question finds only
  daily logs and index hubs. Retry without `--keyword` only if the scoped query returned nothing.
- Read the summaries; open at most the top 1–3 notes (`sio-vault read "<path>" --section "<heading>"`).
  Prefer `confidence: verified`, and `memory` / `decision` notes; distrust `superseded` and `wrong`.

**Expanding.** Judge each result as relevant or merely nearby, then expand from the relevant ones:
`sio-vault neighborhood <relevant…> --keyword <scope> --depth 1 --limit 10 --skip <every path seen>` (the
query prints this as `next`). Stop when answered, when a round adds nothing, or after three rounds —
then say the vault does not have it. Never widen by raising depth or limit on the first query.

**Other reads**: `sio-vault search` (no expansion), `sio-vault node`, `sio-vault path`, `sio-vault route <a> <b>` (how two areas
connect), `sio-vault recent --type decision`. Do not grep or read the vault directory directly.

**Reporting what helped** (a separate rule from retrieval): after using the results of a query you
read, run `sio-vault feedback <queryId> --useful <note>…` for each note your work relied on, or
`sio-vault feedback <queryId> --none`. A read query is reported whether or not it helped; an unread one is
not; a note is not useful merely because it looked relevant.

When the vault lacks the answer and you work it out, it must be captured (`vault-policy vault-capture`).
