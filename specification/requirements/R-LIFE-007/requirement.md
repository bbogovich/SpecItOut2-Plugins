---
id: R-LIFE-007
title: Implementation policy profiles
status: active
version: 0.2.0
rev: 0
page: LIFE.1
slot: reqs
order: 999
source: [F-LIFE-2, SRC-18]
reverse_engineered: true
hash: 81fae34cd5bd
---

C1: Every profile a template names or init derives MUST be a policy topic marked as a profile whose file exists in the plugin's policies.
C2: The `impl-common` policy MUST state the manifest's `implementation` keys, that domain logic lives in a core module free of UI, platform and I/O imports, the initialization questions in order, that lockfiles are committed and warnings are errors.
C3: The `impl-library` policy MUST require the library, its unit test suite, and a reference application that uses only the public API with its own integration tests.
C4: The `impl-server` policy MUST allow production servers only on the Go standard library, ASP.NET Core on .NET LTS, or Rust with Axum, and Node.js only as a prototype or a Next.js front-end tier.
C5: The policies `impl-rust`, `impl-go`, `impl-web`, `impl-server`, `impl-game` and `impl-android` MUST each be 250 to 450 words.
C6: The derivations MUST be: kind `app` → `impl-app`, `library` → `impl-library`, `cli` → `impl-headless`, `service` → `impl-headless` and `impl-server`; platform `windows`, `macos`, `linux`, `web` → `impl-windows`, `impl-macos`, `impl-linux`, `impl-web`, `ios` → `impl-macos` and `impl-mobile`, `android` → `impl-android` and `impl-mobile`; language `rust`, `go` → `impl-rust`, `impl-go`; framework `electron`, `positron`, `qt` → their own profile, `compose` → `impl-android`, `web-components`, `angular`, `react`, `nextjs` → `impl-web`, `macroquad`, `bevy` → `impl-game`, `axum`, `aspnetcore` → `impl-server`.
