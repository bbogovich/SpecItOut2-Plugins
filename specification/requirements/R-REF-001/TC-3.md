---
id: TC-3
title: Failures, keys, result and index
verifies: [C4, C6, C7, C8]
---

`runtime/tests/test_ref.py` `TestLibrary.test_duplicate_titles_and_book_prior` (a second copy of a book gets its own key). A library
holding a file `broken.epub` that is not a zip archive builds the other books and lists `broken.epub` in
`failed` (No automated test yet. for C4 and C7).
