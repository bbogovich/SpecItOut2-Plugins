---
id: R-PLUG-022.CR-3
target: R-PLUG-022
kind: correction
version: 0.4.0
date: 2026-12-14
summary: A record waits for its own command and ignores mentions (SRC-19)
from: 8985d9707e19
to: 6763925fea05
---

## Clauses

@ C5 edit
~ `sio-cost record` MUST find the transcript it was called from, the session's or a subagent's, as the one whose `record` command has no result yet (the newest such [-command),-]{+command). Inside Claude Code (`CLAUDECODE` set)+} and{+ without `--transcript`, when no such command is found it MUST read the transcripts again for up to ten seconds, and then exit 1 recording nothing, saying to run it again; otherwise it MUST take+} the session's [-transcript when there is none.-]{+transcript.+}
@ C16 insert after C15
+ The cost recorder MUST take `sio-cost mark` and `sio-cost record` from a transcript only where the command stands at the start of a simple command (after the start, a newline, `;`, `&&`, `||`, `|` or `(`, with variable assignments and a folder before its name allowed), not where another command mentions it.

## Files

```diff
--- /dev/null
+++ b/TC-4.md
@@ -0,0 +1,10 @@
+---
+id: TC-4
+title: Late transcript lines and mentions
+verifies: [C5, C16]
+---
+
+`SpecItOut/tests/test_cost.py`: with `CLAUDECODE` set, a record whose own command line is appended to the subagent's transcript
+a second after it starts is attributed to that subagent; when the line never appears, it exits 1, says to run it again and
+appends nothing; without `CLAUDECODE` it records the session at once. `grep "sio-cost record" x` and `echo sio-cost mark a`
+move no boundary and start no task; `cd x && PATH=y /p/bin/sio-cost record` does.
```
