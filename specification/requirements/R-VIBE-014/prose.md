The signals are cheap, deterministic and language-neutral: they read only git history and file text,
so they work for any prototype. Only these code signals can turn health red (ADR-VIBE-3).

`dup_exclude` is for copies kept on purpose. An excluded file is not compared at all, so a copy of its text in
a file that is not excluded is not counted either: keep the globs narrow.

Files that use the same libraries begin with the same import lines; that is no copy worth removing, so import
lines are skipped before runs are compared. The rule reads one line at a time: the inner lines of an import
list spread over several lines still count.
