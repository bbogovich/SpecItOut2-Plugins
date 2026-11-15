# Android

Applies to Android apps and libraries. Cross-mobile concerns (interruption, offline, touch targets) are
in `impl-mobile`.

**Language and UI.** Kotlin only; Jetpack Compose for all new UI with Material 3; one activity that hosts
Compose, with navigation inside it. No XML layouts, Fragments or Java in new code. State flows one way:
a `StateFlow` from the model, collected with `collectAsStateWithLifecycle`; events go back as function
calls.

**Modules.** A pure Kotlin/JVM `:core` module holds the domain logic and its coroutines and is tested on
the JVM without an emulator; the `:app` module is the Android adapter. Libraries put the API in `:lib`
with Kotlin explicit-API mode, and the reference app in its own module.

**Build.** Gradle Kotlin DSL only; every version in the catalog `gradle/libs.versions.toml`; the Gradle
wrapper (`gradlew`, `gradle/wrapper/`) committed and verified; dependency locking on every module with
the `gradle.lockfile` files committed. AGP 9 compiles Kotlin itself: no `kotlin-android` plugin. Lint runs
with warnings as errors. Configuration cache and build cache on.

**SDK levels.** `compileSdk` and `targetSdk` follow the latest stable API the current AGP supports and
Google Play's target requirement; `minSdk` is a recorded decision (26 by default). Raising `minSdk` is a
breaking change for users and needs a requirement.

**Concurrency.** Coroutines with structured concurrency: `viewModelScope` or `lifecycleScope`, never
`GlobalScope`; dispatchers injected so tests control them (`kotlinx-coroutines-test`).

**Tests.** JVM unit tests for `:core` and library internals; Compose UI tests in `androidTest` for the
flows a requirement names; a library's reference app carries its integration tests in its `androidTest`
source set. Tests that need a device run on an emulator in CI.

**Security and privacy.** Permissions are the minimum a requirement needs, each requested in context
with a rationale. `android:allowBackup` is off unless a requirement wants backup, with explicit backup
rules. Secrets never ship in the APK; network traffic is HTTPS only (no cleartext). Release builds are
minified with R8 and signed with a key kept outside the repository; Play App Signing for distribution.
