# Native macOS (and Apple platforms)

**Language and UI.** Swift 6 with strict concurrency; SwiftUI for new UI, AppKit only where SwiftUI
cannot. Observation (`@Observable`) for models; `@MainActor` for UI state; no Combine in new code.

**Packages.** Swift Package Manager only; no CocoaPods or Carthage. The core is a package target with no
SwiftUI import. Tests use Swift Testing (`import Testing`); UI tests with XCUITest only for flows a
requirement names.

**Distribution.** An Xcode app project is added when signing starts: App Sandbox on, hardened runtime,
notarized builds; entitlements are the minimum a requirement needs, each justified in the ADR that adds
it. Data under Application Support; preferences in `UserDefaults` with typed keys.

**Platform.** Follow the Human Interface Guidelines: standard menus and shortcuts, Settings scene,
multiple windows where documents are involved, Dark Mode and accessibility (VoiceOver labels, Dynamic
Type where the platform offers it).
