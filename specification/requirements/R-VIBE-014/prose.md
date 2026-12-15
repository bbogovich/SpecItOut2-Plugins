The signals are cheap, deterministic and language-neutral: they read only git history and file text,
so they work for any prototype. Only these code signals can turn health red (ADR-VIBE-3).

`dup_exclude` is for copies kept on purpose. An excluded file is not compared at all, so a copy of its text in
a file that is not excluded is not counted either: keep the globs narrow.
