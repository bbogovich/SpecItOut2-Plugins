**Problem.** Loading every policy into every session costs context on work that never needs it; loading none
lets an agent act without the rules.

**Change.** Policies load on demand, once per context, and the guard enforces the cases that need them.

Merged from F-STAF-3 of the earlier definition (SRC-18): its scoped steering (rules that load by path or
command pattern rather than always) is what the registry's `paths` and `bash` patterns do as built.
