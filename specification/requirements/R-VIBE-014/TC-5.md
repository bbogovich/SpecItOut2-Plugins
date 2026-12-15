---
id: TC-5
title: Import lines are not duplicated code
verifies: [C12]
---

`VibeItOut/tests/test_vibe.py`: two source files sharing only eight import lines give `duplicate_blocks` 0; the same files sharing eight lines of code give 2; a unit check of each form in C12 (Python, JavaScript, C, C#, Rust, CSS), and of lines that are not imports (`important = 1`, `using (var f = Open())`, `user = load()`), tells them apart.
