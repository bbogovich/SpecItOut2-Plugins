The bm25 all-terms-then-any-term order was measured better than query-coverage ranking on an independent set
of 131 questions, and four to seven times faster (ADR-VAULT-3); coverage stays available for measurement.

Migrated from R-VAULT-007, R-VAULT-008 and R-VAULT-014 of the earlier specification (SRC-17). As built, the
earlier coverage score is no longer the default (C1, C10) and the bm25 window is `max(4 × limit, 40)`.

Field weights alone did not keep a short note that mentions a phrase from outranking the notes titled with it (VP-45: "GUI history research", re-run ten times), and long multi-topic notes won all-terms matches (VP-15). Prefix expansion turned short proper nouns and numbers into matches on unrelated words (VP-38: "OPENSTEP 4.2" matched "rev 4"). Capture checks run `search --hybrid`, so a paraphrased existing note is found before a duplicate is written (VP-43).

As built (#36). FTS5's bm25 adds the column-weighted frequencies of a term into one frequency, saturates it, and
normalises it by the length of the whole row; the column weights of C3 therefore bought a long note titled with
every term little against a short note repeating the terms in its body, and the confidence and type factors of C4
then decided the order. Prefix expansion made it worse: `"GUI"*` also matched "guide". The all-terms pass now
keeps a match's full score when the title or the headings hold every term, and 0.4 of it when they hold none,
in proportion between (C13). On the labelled baseline 0.4 and 0.6 gave the same top-1 figure; only at 0.4 does a
`verified` note holding one of the terms in its title stop outranking the `observed` notes titled with all three
(VP-45). The
length normalisation of C14 is bm25's own (b 0.75 over the row length) and needed no change. A whole-token term
of C15 is a quoted FTS5 phrase without `*`, so `4.2` is the tokens `4` `2` in order and nothing else; the
Postgres store builds the same query (`4 <-> 2`, no `:*`).

As built (#39). `search --hybrid` is the seed step of `context` without the expansion: the same fusion, guard and
weak-match rule, up to `--limit` notes (default 12), each with its `similarity` when the vector list holds it. The
best similarity alone decides `weak_match`, so a near note clears the flag the any-term pass would have set. On the
170 `search` queries of the 2026-12-21 baseline set, `--hybrid` left top-1 useful at 0.463 (19 of 41) and raised
recall@3 from 0.663 to 0.768. A scope still decides first: a note without a project stays out of a `--project`
check, hybrid or not.
