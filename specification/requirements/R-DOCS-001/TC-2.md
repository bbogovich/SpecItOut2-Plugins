---
id: TC-2
title: Front matter round trip
verifies: [C3, C4, C5]
---

`dump_fm({'a': 'x: y', 'b': ['p', 'q r'], 'c': None, 'd': '', 'e': '-x'})` in `shared/lib/sio_items.py` writes `a: "x: y"`, `b: [p, q r]`, `c: ~`, `d: ""`, `e: "-x"`, and `parse_fm` reads `k: [a, "b, c"]` as `['a', 'b, c']` and `n: ~` as null. No automated test yet.
