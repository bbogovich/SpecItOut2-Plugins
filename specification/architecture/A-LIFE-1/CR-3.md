---
id: A-LIFE-1.CR-3
target: A-LIFE-1
kind: correction
version: 0.7.3
date: 2026-12-16
issue: "#25"
summary: "as built (#25): the facades api.py and query.py re-export public names and the private names callers reach, not every helper"
from: fb2deb39a707
to: b78e2ea2bfcd
---

## Clauses

@ P3 edit
~ provides: every{+ public+} name of the three modules as [-`lifecycle.<name>`,-]{+`lifecycle.<name>`+} [-which-]{+(`lifecycle.py`+} [-re-exports-]{+star-imports+} [-them,-]{+each module and lists only the underscore names `_xlsx` and `_xml_paras` by hand),+} so the stage steps, `promote.py`, the tests and VibeItOut's init and graduation import or load `lifecycle.py` as before; the layout table `LAYOUTS`, the profile derivation tables and `impl_plan` used by init and its tests

## Files

(none)
