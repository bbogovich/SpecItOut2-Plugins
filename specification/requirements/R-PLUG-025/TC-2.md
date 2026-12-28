---
id: TC-2
title: Shell writes
verifies: [C5, C6]
---

Denied for a `base.md` in an item folder: `echo x >> F`, `echo x >| F`, `printf x | tee -a F`, `sed -i '' s/a/b/ F`, `cp a F`, `mv a F`, and `cd <item> && echo x > base.md`. Allowed: `cat F`, `cp F /tmp/x`, `echo '> F'`, `echo x > "$OUT"`, and `sio-docs record …`.
