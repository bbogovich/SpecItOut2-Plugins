---
id: TC-4
title: Late transcript lines and mentions
verifies: [C5, C16]
---

`SpecItOut/tests/test_cost.py`: with `CLAUDECODE` set, a record whose own command line is appended to the subagent's transcript
a second after it starts is attributed to that subagent; when the line never appears, it exits 1, says to run it again and
appends nothing; without `CLAUDECODE` it records the session at once. `grep "sio-cost record" x` and `echo sio-cost mark a`
move no boundary and start no task; `cd x && PATH=y /p/bin/sio-cost record` does.
