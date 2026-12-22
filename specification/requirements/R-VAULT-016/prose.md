Capture writes the full semantic front matter and indexes in the same operation, so the next query already
finds the note. Keywords are never guessed from text: a wrong scope is worse than none, which the warning
makes visible.

Migrated from R-VAULT-015 and R-VAULT-018 of the earlier specification (SRC-17); project inference, the
folder tag and the vocabulary-tag keywords are new.

Captures without keywords, or with the project id given as a keyword, were invisible to scoped queries (VP-40, VP-27), and the working directory's project was given to notes about another subject (VP-32). Capture now refuses the first two and takes the project from the notes it links to first.

As built (#41): the refusal comes before the existence check, so a capture without keywords is refused even when its file already exists. Tags that `KEYWORDS.md` declares still stand in for `--keywords`, so `--tags geometry` alone is enough when `geometry` is declared. The project from links needs a strict majority of the links: one link to a HackCAD note is enough, while two links split between two projects fall back to the working directory.
