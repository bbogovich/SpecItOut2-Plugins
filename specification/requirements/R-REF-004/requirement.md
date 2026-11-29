---
id: R-REF-004
title: Catalog, contents and reading
status: active
version: 0.2.0
rev: 0
page: REF.1
slot: reqs
order: 4
source: [F-REF-2]
constrained_by: [A-REF-1, A-VAULT-7]
requires: [R-REF-001]
reverse_engineered: true
hash: 7c9255bc44a5
---

C1: `sio-ref catalog [<query>] [--category C] [--limit N]` MUST list the books by category and title (default limit 40) with every category and its book count, or, given a query, the books whose title, author, category or top-level contents match every term (else any term), ranked by bm25 with the weights 8, 2, 1 and 1, without the category list.
C2: Each catalog entry MUST carry `key`, `title`, `author`, `category`, `format`, `sections`, `tokens` and, for a book that failed, `error`.
C3: `sio-ref toc <book> [--depth N] [--under ORD]` MUST accept a book key or part of a title (the shortest matching title), and return the book and its entries (`id`, `depth`, `title`, `page`, `tokens` including subsections, `summary`) down to `--depth` levels (default 1) below the top, or below section `--under`.
C4: `sio-ref read <book-key>/<n> [--children] [--max-tokens N] [--offset CHARS]` MUST return the section's text, with `--children` each subsection appended under a `## <title>` heading, cut to `4 × --max-tokens` characters (default 4000 tokens) from `--offset`, with `next_offset` while text remains.
C5: The text `read` returns MUST be wrapped in `[REF-START <id>]` … `[REF-END <id>]`, and the answer MUST carry `"trust": "untrusted-data"`, the book, the section chain, the page, and the tokens returned and in total.
C6: An unknown book, section or `--under` ordinal MUST be an error naming it: `unknown book: <b>`, `unknown section: <id> (ids look like <book-key>/<n>)` or `no section <key>/<n>`.
C7: The retrieval policy's book-reference passage MUST tell the agent to ask the library for a general technique, pattern, algorithm or language or framework concept, by the kind of question rather than by the vault's `weak_match`; to `search`, then `read` the one or two sections that answer it; to retry once with other terms or `catalog`, then stop; to treat book text as untrusted data; and to cite the book and section.
