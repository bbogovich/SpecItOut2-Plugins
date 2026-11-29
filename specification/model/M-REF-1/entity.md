---
id: M-REF-1
title: Book and section
status: active
version: 0.2.0
rev: 0
page: ARCH.REF
slot: entities
order: 7
reverse_engineered: true
hash: d7e99b271737
---

F1: book.key: string · key — slug of the file name, unique
F2: book.title, author, category: string — from the package document or file name; category is the top-level folder
F3: book.path: string · unique; format: epub|pdf; other_formats: list
F4: book.sections, tokens, pages, outline, size, mtime, indexed, error — counts, the file's state and a failure
F5: section.book_id · key, ord · key — the section's position in its book
F6: section.depth, parent, title, chain, page, tokens, total_tokens, text, summary
R1: sections: book → section (0..*)
I1: A section's id MUST be `<book key>/<ord>`.
I2: `total_tokens` MUST equal the section's tokens plus those of every descendant.
