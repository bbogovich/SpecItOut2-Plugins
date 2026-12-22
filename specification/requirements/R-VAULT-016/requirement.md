---
id: R-VAULT-016
title: Capture writes and indexes in one operation
status: active
version: 0.10.10
rev: 2
page: VAULT.1
slot: reqs
order: 16
source: [F-VAULT-5]
constrained_by: [A-VAULT-4]
requires: [R-VAULT-005]
reverse_engineered: true
hash: 22d4087d87e0
refs: [R-VAULT-022, R-VAULT-023, R-VAULT-024]
---

C1: `sio-vault capture <title>`, `memory <decision>` and `trouble <symptom>` MUST write a note with the front matter `title`, `type`, `tags`, `keywords`, `projects` (when any), `status`, `confidence`, `source` (when given), `origin` (when set), `created`, `updated`, `session` and `supersedes` (when given) and `links`, followed by `# <title>`, the body and a `## Related` list of its links.
C2: A capture MUST index the note, every note that received a backlink and every note it superseded before returning `{status: "created", path, type, links, backlinked, indexed}`.
C3: A capture MUST be written to `<memoryDir>/<project>/` (a memory or decision note with a project), `<memoryDir>/` (one without), `<dailyDir>/` (a daily note) or `<inboxDir>/` (every other type), named by the slug of `--slug` or of the title (at most 72 characters), unless `--path` names the file.
C4: A capture MUST NOT overwrite an existing note unless `--overwrite` is given; it MUST return `status: "exists"` and leave the file unchanged.
C5: `memory` MUST write a `memory` note of **Decision**, **Why** and **How to apply** (and **Alternatives rejected** and **Evidence** when given), and `trouble` a `troubleshooting` note of **Symptom**, **Root cause**, **Fix** and **Prevention** (and **Tried and rejected** and **Environment** when given); both MUST default to confidence `verified`, to the sources `session decision` and `troubleshooting session`, and to the first 80 characters of the decision or symptom as title.
C6: A capture MUST add its type and its projects to its tags, and `ai-note` for a memory or decision note; an unknown `--type` MUST become `derived`, the confidence MUST default to `derived` and the status to `active`; without `--body`, the type's template body MUST be written.
C7: Capture MUST NOT infer keywords from the text: without `--keywords`, the tags that `KEYWORDS.md` declares MUST stand in and be reported in `keywordsDerived`; a capture, `memory` or `trouble` that would be left without keywords, and a `--keywords` value that is an inventory project id, MUST be refused with exit 2 before anything is written, the latter naming `--project <id>`.
C8: Without `--project`, capture MUST take the project that more than half of its `--link` targets carry (none when two projects tie), else the working directory's project (R-VAULT-022), and report it in `projectInferred` as `{project, source, hint}` with `source` `links` or `cwd`; `--project none` MUST mean no project; a capture made outside any registered project, below the home folder and outside the vault, MUST be tagged with the working folder's slug and record it as `origin`; an id the inventory does not define MUST be named in `projectWarning`.
C9: A created note MUST be recorded in the query log's captures (R-VAULT-023) and logged as a `note_created` event (R-VAULT-024).
C10: `sio-vault log <entry> [--section S] [--date D] [--time HH:MM] [--tags T,…] [--links N,…]` MUST append `- **<time>** <entry> [[links]] #tags` at the end of the `## Work Log` section (or `--section`) of `<dailyDir>/<date>.md`, adding the section when it is missing and creating the daily note with front matter when it does not exist, and MUST index it.
C11: `capture` without a title, `memory` without a decision, `trouble` without a symptom and `log` without an entry MUST be errors.
