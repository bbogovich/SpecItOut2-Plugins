**Problem.** Fast prototyping piles up duplication, large files and documents that lag the code. Without a
measure, cleanup happens too late or never.

**Change.** `vio health` gives a cheap, repeatable reading from git and the files. An audit every ten issues
(by default), or when health turns amber or red, runs five auditors: four correct documents to the code, and
the code auditor files refactors for the queue. Document signals are information only (ADR-VIBE-3).

Migrated from F-LIFE-3 of the earlier definition (SRC-18), checked against the code.
