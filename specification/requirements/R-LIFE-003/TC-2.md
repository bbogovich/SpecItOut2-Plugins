---
id: TC-2
title: Dry run and refusal
verifies: [C1, C2]
---

No automated test yet. Run `sio init --name A --layout consolidated --dir D`: the output has `"dry_run": true` and
`D` does not exist afterwards. Then apply it and run the same `--apply` again: the second exits non-zero with
`already declares definition, design, specification — refusing`, and no file under `D` changes.
