---
id: R-VAULT-007.CR-2
target: R-VAULT-007
kind: correction
version: 0.10.6
date: 2026-12-21
issue: "#36"
summary: "as built (#36): C1 names the whole-token exception of C15; TC-5 names the tests of C13-C15; prose says why field weights alone did not rank titles first"
from: 84dc74998ede
to: a873cbfefe97
---

## Clauses

@ C1 edit
~ `sio-vault search` MUST rank by bm25 by default: a pass requiring every term (each term matched as a [-prefix)-]{+prefix, except the whole-token terms of C15)+} first, and a pass accepting any term only when the first returns nothing after scope and filters.

## Files

```diff
--- a/TC-5.md
+++ b/TC-5.md
@@ -6,2 +6,9 @@
 
-To be written by #36 and #39 in `runtime/tests/`: on a fixture vault, a note titled "GUI history research" ranks above a shorter note mentioning the phrase in its body; of two body-only matches the shorter ranks first; "OPENSTEP 4.2" does not match a note containing only "4" or "42x", and "Psion" does not match "psionic"; `search --hybrid` returns `retrieval.mode: hybrid` with stub vectors and full text without them.
+`runtime/tests/test_vault_fulltext_ranking.py`: `TitleFirstTests.test_title_match_ranks_ahead_of_a_short_body_match`
+and `test_heading_match_ranks_ahead_of_a_body_match_other_factors_equal` (C13);
+`LengthTests.test_the_shorter_body_match_ranks_first` (C14);
+`WholeTokenTests.test_a_dotted_number_matches_only_its_sequence`, `test_a_short_capitalised_term_is_not_a_prefix`
+and `test_a_lower_case_or_long_term_is_still_a_prefix` (C15).
+
+C16, to be written by #39 in `runtime/tests/`: `search --hybrid` returns `retrieval.mode: hybrid` with stub vectors
+and full text without them.
--- a/prose.md
+++ b/prose.md
@@ -7 +7,13 @@
 Field weights alone did not keep a short note that mentions a phrase from outranking the notes titled with it (VP-45: "GUI history research", re-run ten times), and long multi-topic notes won all-terms matches (VP-15). Prefix expansion turned short proper nouns and numbers into matches on unrelated words (VP-38: "OPENSTEP 4.2" matched "rev 4"). Capture checks run `search --hybrid`, so a paraphrased existing note is found before a duplicate is written (VP-43).
+
+As built (#36). FTS5's bm25 adds the column-weighted frequencies of a term into one frequency, saturates it, and
+normalises it by the length of the whole row; the column weights of C3 therefore bought a long note titled with
+every term little against a short note repeating the terms in its body, and the confidence and type factors of C4
+then decided the order. Prefix expansion made it worse: `"GUI"*` also matched "guide". The all-terms pass now
+keeps a match's full score when the title or the headings hold every term, and 0.4 of it when they hold none,
+in proportion between (C13). On the labelled baseline 0.4 and 0.6 gave the same top-1 figure; only at 0.4 does a
+`verified` note holding one of the terms in its title stop outranking the `observed` notes titled with all three
+(VP-45). The
+length normalisation of C14 is bm25's own (b 0.75 over the row length) and needed no change. A whole-token term
+of C15 is a quoted FTS5 phrase without `*`, so `4.2` is the tokens `4` `2` in order and nothing else; the
+Postgres store builds the same query (`4 <-> 2`, no `:*`).
```
