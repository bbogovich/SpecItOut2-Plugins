---
id: TC-1
title: Run, question, answer
verifies: [C1, C2, C5, C7, C8, C9]
---

`SpecItOut/tests/test_delegate.py` with a stand-in `opencode` that follows the contract: "background run
returns an id", "a question ends the run in needs-input", "prompt carries the contract and the peer-review
stance", "answer resumes to done", "each run records a cost line", "run folders are git-ignored", "answering a
finished run is refused".
