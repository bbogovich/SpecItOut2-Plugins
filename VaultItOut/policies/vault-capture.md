# Vault capture

Capture mid-task, the moment a finding exists, without being asked, when:
a fact took two or more tool calls and was not obvious from the code; a tool behaved differently
than documented; you root-caused a failure; you applied a workaround the code will not explain; you
met a toolchain the vault does not cover; a problem recurred; or a decision was made whose rationale
the code will not show. Not for common knowledge, things already captured, or routine changes.

**Check first**: `sio-vault search "<key phrase>" --keyword <scope> --limit 5`; update an existing note
rather than writing a near-duplicate.

| Finding | Command |
|---|---|
| Bug and root cause | `sio-vault trouble "<symptom>" --root-cause … --fix … --prevention … [--tried …]` |
| Decision with rationale | `sio-vault memory "<decision>" --why … --how-to-apply … --project …` |
| Tool behaviour · worked-out fact · concept | `sio-vault capture "<title>" --type toolchain\|derived\|concept --body …` |
| Work log entry | `sio-vault log "<outcome and why it matters>" --tags <project> --links <note>` |

One finding per note. Find link targets with `sio-vault search` before linking (a guessed name is a
dangling link), write only through `sio-vault` (never a note file directly), and after a batch of
captures check `sio-vault doctor` for dangling links or invalid relations you introduced.

Every capture carries `--confidence` (verified = you ran it and saw it — never overstate it; documented;
derived; observed; assumed), `--keywords` (the two or three scopes a future search would use, from the existing
vocabulary — never a new keyword for one note; fix later with `sio-vault meta <note> --add-keywords …`) and at least one `--link "<target>:<relation>:<weight>[:<why>]"`.
Relations come from the closed vocabulary (`sio-vault vocab`); `relates-to` may not exceed 0.5. Links at
0.5 or more are reciprocated automatically.

**Correcting the record**: never write a contradicting note beside a wrong one —
`sio-vault memory "<corrected fact>" --supersedes "<old>" --link "<old>:supersedes:0.9"`. If two notes
contradict and you cannot tell which is right, raise it with the developer.

**Daily log**: one to six outcome entries per session — a feature, a fix, a decision, and especially
an approach abandoned. Report each capture inline in one line: `[vault] captured: <path>`.

**Read-only areas**: folders listed in `readOnlyPrefixes` of `~/.claude/specitout.json` are queried
but never written; the CLI refuses, and nothing works around it.
