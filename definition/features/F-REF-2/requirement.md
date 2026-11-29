---
id: F-REF-2
title: Find and read book sections as cited, untrusted text
status: active
version: 0.2.0
rev: 0
page: FEAT.REF
slot: features
order: 12
source: [SRC-13]
reverse_engineered: true
hash: 4cc00c4ac936
---

G1: An agent must find the one or two book sections that answer a question and read them whole, citing them, without reading a book's text as instructions.
C1: `sio-ref search "<terms>"` returns the sections that contain every term, at most three per book, with a snippet, the section path and its size.
C2: `sio-ref catalog` lists or searches the books; `sio-ref toc <book>` shows a book's contents with section ids and sizes.
C3: `sio-ref read <book>/<n>` returns a section's text, optionally with its subsections, in pages of a token budget, fenced as untrusted data.
C4: The retrieval policy tells the agent when to ask the library (a general technique, not this project's own decisions) and to cite the book and section.
AC1: A search whose terms no section holds together returns no results and a hint to try other terms or `catalog`.
AC2: `sio-ref read` returns text between `[REF-START <id>]` and `[REF-END <id>]` with `trust: untrusted-data`.
AC3: A section longer than `--max-tokens` comes back with a `next_offset` to read the rest.
