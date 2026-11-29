**Problem.** Every new implementation repository reinvents its layout, build commands and conventions.

**Change.** A catalogue of bootstrap templates (`shared/templates/implementation/`) gives each kind and
platform a starting point, and the matching policy profiles (`impl-common`, `impl-library`, `impl-rust`, …) say
how such a project is built and managed.

Migrated from F-LIFE-4 and F-PIPE-10 of the earlier definition (SRC-18); the library's reference application is
now a policy rule (`impl-library`), not a build check. The docs-branch rule is migrated from R-INIT-009 of the
earlier specification (SRC-17).
