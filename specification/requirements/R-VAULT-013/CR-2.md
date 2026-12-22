---
id: R-VAULT-013.CR-2
target: R-VAULT-013
kind: correction
version: 0.10.7
date: 2026-12-21
issue: "#37"
summary: "as built (#37): latest-result tie-break in search and hybrid context, within a fusion tier; embedded text without symbol tokens, formula-dense chunks behind heading and summary, hash over the embedded text with a rule version; TC-4 and TC-6 name their tests"
from: 93902fb03b30
to: 1a29a6732e2b
---

## Clauses

@ C12 edit
~ Before a chunk is embedded, [-tokens-]{+every+} [-made-]{+whitespace-separated+} [-only-]{+token+} [-of-]{+that+} [-digits,-]{+holds+} [-units,-]{+no letter (digits,+} operators and [-symbols-]{+symbols,+} [-(such-]{+such+} as `0.397`, `±15`, [-`@3`,-]{+`→`,+} [-`→`)-]{+`(59/59)`) or is a number with a unit (`15ms`, `3.2GB`, `40%`)+} MUST be left out of the embedded [-text;-]{+text, and a line left empty dropped; a token with a letter in it (`recall@3`, `R-VAULT-013`) MUST be kept, and+} the [-stored-]{+note+} [-chunk-]{+and+} [-text-]{+its full-text row+} MUST NOT change.
@ C13 edit
~ A chunk whose [-tokens-]{+section+} [-are-]{+text has+} more than 40% formula or symbol tokens{+ (the tokens C12 leaves out, and tokens with an operator such as `=`, `@`, `→` or `±`; markdown bullets, table pipes, rules and list numbers counted as neither)+} MUST be embedded with its heading and the note's summary [-as-]{+(its+} [-a-]{+enrichment+} [-prefix.-]{+summary, else the index's `summary`) after the title and keywords.+}
@ C14 replace
- A change to the embedded text of a chunk MUST invalidate its vector, so that `vectors sync` re-embeds it.
+ A chunk's hash MUST be taken over its embedded text, so that a change to that text invalidates its vector, and a whole-vault pass (`index`, `vectors sync`) MUST re-chunk every note once when the index records another embedded-text rule (`embed_text_rule` in its meta), re-embedding only the chunks whose embedded text changed.

## Files

```diff
--- a/TC-6.md
+++ b/TC-6.md
@@ -6,2 +6,2 @@
 
-To be written by #37 in `runtime/tests/`: with a recording stub embedder, a chunk `recall@3 0.62 → 0.71` is embedded without the figures and arrow and stored unchanged; a formula-dense chunk is embedded with its heading and the summary first; changing the rule's output re-embeds the chunk at the next sync.
+`runtime/tests/test_vault_latest_and_embedded_text.py` `EmbeddedTextTests.test_symbols_are_left_out_and_the_note_is_unchanged` (with a recording stub embedder, `recall@3 0.62 → 0.71` is embedded as `recall@3`; the note and its full-text row keep the figures), `test_formula_dense_chunk_gets_heading_and_summary` and `test_changed_embedded_text_is_re_embedded_at_the_next_sync` (a new rule re-embeds the one chunk whose embedded text changed, on an incremental pass).
\ No newline at end of file
--- a/prose.md
+++ b/prose.md
@@ -8 +8,3 @@
 Figures and symbols carry little meaning for the embedder and drew unrelated vector neighbours (VP-31), while formula-dense notes ranked below thinner notes for their own topic (VP-34).
+
+Only the embedder's input changes: full-text search still matches `0.397` or `hit@1`, and reading a note returns it as written. Because the hash is over the embedded text, a chunk the rule leaves as it was keeps its vector when the rule changes.
```
