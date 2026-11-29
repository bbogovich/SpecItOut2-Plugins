---
id: R-REF-001
title: Building the library index
status: active
version: 0.2.0
rev: 0
page: REF.1
slot: reqs
order: 1
source: [F-REF-1]
constrained_by: [A-REF-1]
decisions: [ADR-REF-1]
reverse_engineered: true
hash: 02e6ccd91506
---

C1: `sio-ref build [--root DIR]` MUST take the library folder from `--root`, else `SIO_REF_ROOT`, else `ref.root` in the configuration file (`~/.claude/specitout.json`, or `VG_CONFIG`), else the folder of the previous build, and MUST return the error `no library folder: set ref.root in ~/.claude/specitout.json, or pass --root` when none is set and `library folder not found: <dir>` when it is no folder.
C2: The build MUST walk the folder for `.epub` and `.pdf` files, skipping the top-level folders listed in `ref.exclude`, and keep one title per file name within a folder, preferring the EPUB and listing the other format in `other_formats`; a book's category MUST be its top-level folder.
C3: A book whose size is unchanged and whose modification time differs by less than a second MUST be left as indexed unless `--force` is given; a changed book's rows MUST be replaced in one transaction.
C4: A book that cannot be read MUST be stored with its error, listed in `failed` with its path and error, and MUST NOT stop the build.
C5: A build of the whole library (neither `--only TEXT` nor `--limit N`) MUST remove the books whose files are gone; `--only` MUST keep the titles whose path contains the text, and `--limit` the first N.
C6: Each book MUST get a key, the slug of its file name (at most 48 characters, `book` when empty), with the first six hexadecimal digits of the SHA-1 of its path appended when that key is taken; a rebuilt book MUST keep its key.
C7: The build MUST return `root`, `titles`, `indexed`, `unchanged`, `failed`, `removed` and `seconds`, print progress to stderr every ten titles, and record `root` and `built` in the index's meta table.
C8: The index MUST be the SQLite file `--db`, else `SIO_REF_DB`, else `ref.db`, else `~/.specitout/ref.sqlite`, holding the tables `books`, `sections` and `meta` and the FTS5 tables `section_fts` (title, chain, body) and `book_fts` (title, author, category, top-level contents), with the Porter tokenizer.
C9: `SIO-Vault/scripts/setup_ref.sh [--prefix DIR]` MUST build the PDF helper `ref-pdf` from `native/ref-pdf/main.swift` with `swiftc` and PDFKit into `<prefix>/bin` (default `~/.specitout/bin`), and MUST stop with a message naming the Xcode command line tools when `swiftc` is missing.
