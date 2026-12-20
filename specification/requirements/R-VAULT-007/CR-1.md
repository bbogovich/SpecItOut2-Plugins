---
id: R-VAULT-007.CR-1
target: R-VAULT-007
kind: revision
version: 0.10.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: 3265b8bb9a44
to: 84dc74998ede
---

## Clauses

@ C13 insert after C12
+ In the all-terms pass, a note whose title or a heading contains every term MUST rank ahead of a note that contains them only in its body, other factors equal.
@ C14 insert after C13
+ The body's bm25 contribution MUST be normalised for note length, so that of two notes matching every term only in the body, with the same term frequency, the shorter ranks first.
@ C15 insert after C14
+ A term of five or fewer characters written with a capital in the query, and a term containing a digit, MUST be matched as whole tokens, not as a prefix; a dotted number such as `4.2` MUST match only that sequence of tokens.
@ C16 insert after C15
+ `search --hybrid` MUST seed as a hybrid `context` does (R-VAULT-014.C1, C10, C11) and return the shape of a `search` answer, with `retrieval.mode` `hybrid`; without vectors it MUST run full text and say so in `retrieval.note`.

## Files

```diff
--- /dev/null
+++ b/TC-5.md
@@ -0,0 +1,7 @@
+---
+id: TC-5
+title: Titles first, length, prefixes and hybrid search
+verifies: [C13, C14, C15, C16]
+---
+
+To be written by #36 and #39 in `runtime/tests/`: on a fixture vault, a note titled "GUI history research" ranks above a shorter note mentioning the phrase in its body; of two body-only matches the shorter ranks first; "OPENSTEP 4.2" does not match a note containing only "4" or "42x", and "Psion" does not match "psionic"; `search --hybrid` returns `retrieval.mode: hybrid` with stub vectors and full text without them.
--- a/prose.md
+++ b/prose.md
@@ -5 +5,3 @@
 earlier coverage score is no longer the default (C1, C10) and the bm25 window is `max(4 × limit, 40)`.
+
+Field weights alone did not keep a short note that mentions a phrase from outranking the notes titled with it (VP-45: "GUI history research", re-run ten times), and long multi-topic notes won all-terms matches (VP-15). Prefix expansion turned short proper nouns and numbers into matches on unrelated words (VP-38: "OPENSTEP 4.2" matched "rev 4"). Capture checks run `search --hybrid`, so a paraphrased existing note is found before a duplicate is written (VP-43).
```
