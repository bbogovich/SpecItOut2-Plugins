---
id: M-LIFE-5
title: Template metadata
status: active
version: 0.2.0
rev: 0
page: ARCH.LIFE
slot: entities
order: 999
reverse_engineered: true
hash: 1bff87fdd162
---

F1: id, title: string · the folder name and a description
F2: kind: string · `app`, `library`, `cli`, `service` or `other`
F3: platforms, targets: list
F4: framework, language: string or null
F5: profiles: list · policy topics
F6: build, test: string · commands, may hold placeholders
F7: gitignore, scaffold, post, remove, allow: list
F8: status: string · `ready` or `provisional`
F9: verified: boolean · false for a template never built where it was written (default true)
F10: preference: integer · ranking nudge (default 0)
F11: notes: string · must contain `NOT VERIFIED` when `verified` is false
F12: prototypeOnly: boolean · on `node-prototype-server`; read by no code
I1: `id` MUST equal the template's folder name.
