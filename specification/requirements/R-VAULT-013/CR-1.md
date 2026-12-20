---
id: R-VAULT-013.CR-1
target: R-VAULT-013
kind: revision
version: 0.10.0
date: 2026-12-20
issue: "#34"
summary: "#34: compare actors left out of curation, project scope in feedback reports, labelled baseline set and replay (VP-42)"
from: dee6134c06a3
to: 93902fb03b30
---

## Clauses

@ C12 insert after C11
+ Before a chunk is embedded, tokens made only of digits, units, operators and symbols (such as `0.397`, `±15`, `@3`, `→`) MUST be left out of the embedded text; the stored chunk text MUST NOT change.
@ C13 insert after C12
+ A chunk whose tokens are more than 40% formula or symbol tokens MUST be embedded with its heading and the note's summary as a prefix.
@ C14 insert after C13
+ A change to the embedded text of a chunk MUST invalidate its vector, so that `vectors sync` re-embeds it.

## Files

```diff
--- /dev/null
+++ b/TC-6.md
@@ -0,0 +1,7 @@
+---
+id: TC-6
+title: Embedded text
+verifies: [C12, C13, C14]
+---
+
+To be written by #37 in `runtime/tests/`: with a recording stub embedder, a chunk `recall@3 0.62 → 0.71` is embedded without the figures and arrow and stored unchanged; a formula-dense chunk is embedded with its heading and the summary first; changing the rule's output re-embeds the chunk at the next sync.
--- a/prose.md
+++ b/prose.md
@@ -6 +6,3 @@
 model's published files and share one tokenizer, but no automated parity check exists in the suite.
+
+Figures and symbols carry little meaning for the embedder and drew unrelated vector neighbours (VP-31), while formula-dense notes ranked below thinner notes for their own topic (VP-34).
```
