---
id: R-REF-003
title: Searching sections
status: active
version: 0.2.0
rev: 0
page: REF.1
slot: reqs
order: 3
source: [F-REF-2]
constrained_by: [A-REF-1]
requires: [R-REF-001]
reverse_engineered: true
hash: e0636c5dc12e
---

C1: `sio-ref search "<terms>" [--book B] [--category C] [--limit N]` MUST match the query's terms (lower-cased, stopwords removed, each quoted) against the sections' titles, title chains and text, ranked by bm25 with the weights 6, 3 and 1.
C2: `search` MUST return only sections that contain every term; when none does, the any-term matches MUST be returned only with `--loose`.
C3: `search` MUST return at most `--limit` results (default 10) and at most three per book, each with `id` (`<book-key>/<n>`), `book`, `category`, `section`, `page`, `tokens`, `with_subsections`, `score`, `snippet` and, when one was imported, `summary`, and MUST list up to five `books`.
C4: The answer MUST carry `match_mode` (`all terms`, `any term`, or `none` when nothing is returned), `count`, the time in `ms` and a `hint`: how to read a result, or, with no result, that the library probably does not cover the question in these words, to try other terms or `sio-ref catalog`.
C5: `--book` MUST accept a book key or part of a title, an unknown book being the error `unknown book: <b>`; `--category` MUST match the category ignoring case.
C6: `SIO_REF_RANK=v2` MUST use instead a fallback requiring any two terms (`two or more terms`), add to each score 4.0 × the share of query terms found in its book's title or top-level contents, and return one copy of a title stored twice.
