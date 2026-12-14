---
id: TC-3
title: Delegation defaults
verifies: [C2, C7, C8]
---

`SpecItOut/tests/test_delegate.py`: with `summarize` absent from `delegation`, `which summarize` answers `subagent`,
`general-purpose`, `haiku`, source `default`; with it null, `session` and source `config`; `which triage` (absent, no
default) answers `session` and source null; `list` gives the five defaults their models.
