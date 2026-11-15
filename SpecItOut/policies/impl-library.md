# Libraries

A library project contains three parts, created by its bootstrap template and kept together:

1. **The library** — the public API and its implementation. Everything not meant for callers is
   internal. The public API is documented in code, versioned semantically, and changed only through a
   requirement; a breaking change is a major version.
2. **Its test suite** — unit tests that may reach internals.
3. **A reference application** — a small program that uses the library exactly as an application would,
   through the public API only, illustrating each requirement's main use. It has **its own test suite**:
   these are the integration tests, and they too use the public API only (no internal access).

**Rules.** No global mutable state; no output to stdout or stderr except through a logging interface the
caller supplies; no process exit; errors are typed and documented. Dependencies are a cost passed on to
every consumer: the fewest possible, each justified under `dependencies`, never a GPL dependency in a
library meant for others to link. Thread-safety is stated per public type.

**The reference app is the library's demo and its contract.** A requirement is implemented when the
library, its unit tests, the reference app's use of it and an integration test exist. The ledger records
the reference-app pages that explain the use.
