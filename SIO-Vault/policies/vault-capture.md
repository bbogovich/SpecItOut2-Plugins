# Vault capture

Capture mid-task, the moment a finding exists, without being asked, when:
a fact took two or more tool calls and was not obvious from the code; a tool behaved differently
than documented; you root-caused a failure; you applied a workaround the code will not explain; you
met a toolchain the vault does not cover; a problem recurred; or a decision was made whose rationale
the code will not show. Not for common knowledge, things already captured, or routine changes.

**Check first**: `sio-vault search "<key phrase>" --hybrid --keyword <scope> --limit 5` (by words and by
meaning); update an existing note rather than writing a near-duplicate. `weak_match` on the result (best
similarity below the level `sio-vault vectors status` shows) means it is probably not recorded; report that
check with `feedback <queryId> --absent` and capture. A write that returns `nearCopy` names a note that is
very close: supersede or update it if yours restates it, link them with `extends` if yours adds to it.

| Finding | Command |
|---|---|
| Bug and root cause | `sio-vault trouble "<symptom>" --root-cause … --fix … --prevention … [--tried …] --keywords …` |
| Decision with rationale | `sio-vault memory "<decision>" --why … --how-to-apply … --keywords … --project <id>[,<id>]` |
| Tool behaviour · worked-out fact · concept | `sio-vault capture "<title>" --type toolchain\|derived\|concept --body … --keywords …` |
| Work log entry | `sio-vault log "<outcome and why it matters>" --tags <project> --links <note>` |

One finding per note. Find link targets with `sio-vault search` before linking (a guessed name is a
dangling link), write only through `sio-vault` (never a note file directly), and after a batch of
captures check `sio-vault doctor` for dangling links or invalid relations you introduced.

Every capture carries `--confidence` (verified = you ran it and saw it — never overstate it; documented;
derived; observed; assumed), `--keywords` (the two or three scopes a future search would use, from the existing
vocabulary — never a new keyword for one note; fix later with `sio-vault meta <note> --add-keywords …`; a capture
left without keywords, and a project id given as a keyword, are refused), for a note that belongs to project work
`--project <id>[,<id>]` (ids from `sio-vault projects`; when omitted, the project most `--link` targets carry is
used, else the working directory's — `projectInferred` says which; `--project none` marks a note as not project
work), and at least one `--link "<target>:<relation>:<weight>[:<why>]"`.
Relations come from the closed vocabulary (`sio-vault vocab`); `relates-to` may not exceed 0.5. Links at
0.5 or more are reciprocated automatically.

**Researched information needs citations**: a note that records what you found in sources — web pages,
papers, documentation, release notes, benchmarks, another repository — cites each claim's source: a URL,
DOI or arXiv id, or a file path with its version, plus the date you checked it (`(checked 2026-11-16)`).
Put the citation beside the claim it supports, not only at the end, and the main source in `--source`.
A figure, version or benchmark result without a source is not captured as fact; if the source is lost,
say so in the note and capture it at `--confidence assumed`. Your own measurements cite the command or
script and data set that produced them instead.

**Correcting the record**: never write a contradicting note beside a wrong one —
`sio-vault memory "<corrected fact>" --supersedes "<old>" --link "<old>:supersedes:0.9"`. `--supersedes`
also sets the old note's `status: superseded`, so retrieval stops returning it, and does not count it as a
near-copy of the correction. If two notes contradict and you cannot tell which is right, raise it with the
developer.

**Daily log**: one to six outcome entries per session — a feature, a fix, a decision, and especially
an approach abandoned; tag each with the project id (`--tags <project>`) and end the session's last entry
with what is next, so the next session's handoff query finds it. Report each capture inline in one line:
`[vault] captured: <path>`.

**Read-only areas**: folders listed in `readOnlyPrefixes` of `~/.claude/specitout.json` are queried
but never written; the CLI refuses, and nothing works around it.
