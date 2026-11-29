---
id: R-LIFE-014
title: Source records and ingest batches
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-6, SRC-18]
reverse_engineered: true
hash: 6dfe4a6d6a06
---

C1: `sio source` MUST write into the `sources/` folder of the tier named by `--tier`, else the definition's, else the first document tier held in the project or its docs worktree (`docs.worktree` in the manifest).
C2: `sio source` MUST refuse a `--tier` the repository does not hold, and a repository holding no document tier (`this repository holds no document tier; ingest in the definition or design repository`).
C3: `sio source add` MUST require `--title` and MUST record `--text`, or else the content of the first `--file`.
C4: A source record MUST be `SRC-<n>.md`, `n` one more than the highest `SRC-` number in the folder, with front matter `id`, `title`, `recorded` (today's date) and, for an ingested file, `file`, and a body quoting every line of the text with `> `.
C5: `sio source ingest` MUST require one `--file` per document, each an existing file or an Apple iWork package folder, and MUST refuse otherwise (`source ingest needs --file for each document, and each must exist`).
C6: Each ingested source MUST be titled by `--title` when one file is given, and by the file's stem otherwise.
C7: Ingest MUST write a batch record `ING-<n>.md` with `id`, `title` (`--title`, else the first file's stem), `recorded`, `sources`, `status: pending` and, with `--issue`, `issue`, and a body saying `ingest-analyst` proposes the candidates and the owner decides each.
C8: Ingest MUST print `{"batch": "ING-<n>", "path": …, "sources": […]}`, each source with `source`, `path`, `text` (false when only an asset note was recorded) and `images`.
