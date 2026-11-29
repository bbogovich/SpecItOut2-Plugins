---
id: R-ISSUE-002
title: Issue and comment files
status: active
version: 0.2.0
rev: 0
page: ISSUE.1
slot: reqs
hash: c9d87af1bec2
source: [F-ISSUE-1]
constrained_by: [A-ISSUE-4]
order: 2
reverse_engineered: true
---

C1: The branch store MUST keep each issue as `issues/issue-NNNNN.md` (the id zero-padded to at least five digits) and each comment as `issues/issue-NNNNN-CC.md` (the comment number padded to at least two).
C2: Each file MUST be front matter between `---` lines in the client's YAML subset, followed by the Markdown body, with an issue's known keys in the order M-ISSUE-1 gives.
C3: The branch store MUST order issues and comments numerically, never lexically.
C4: The branch store MUST carry front-matter keys it does not know through every rewrite verbatim.
C5: The branch store MUST refuse an issue or note file whose `id` does not match its file name.
C6: The branch store MUST refuse to overwrite an existing comment file when adding a comment.
C7: The branch store MUST write every file atomically: a temporary file in the same directory, then a rename.
C8: The issue client MUST give a new issue in a local project the next id after the highest present, starting at 1.
