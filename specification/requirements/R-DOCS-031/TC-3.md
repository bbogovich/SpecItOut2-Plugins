---
id: TC-3
title: Naming the pack
verifies: [C4, C5, C6]
---

`SpecItOut/tests/test_design_tier.py`: `mockups pack swiftui` with a missing screen refuses, naming it and `mockups exempt --missing`, and leaves `docs.json` byte-for-byte unchanged; after the exemption it writes `"mockups": {"pack": "swiftui"}` and keeps the other keys. With a stub `mockitdown` module offering `swiftui` only, `mockups pack nosuch` refuses listing `swiftui`; with no `mockitdown` importable it writes the pack and reports `pack_checked: false`.
