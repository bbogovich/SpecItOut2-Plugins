# Mobile and tablet (iOS, iPadOS, Android)

Platform rules live in `impl-macos` (Swift, SwiftUI, packages — which iOS and iPadOS follow) and
`impl-android`. This topic holds what every mobile target shares.

**iOS/iPadOS specifics.** Size classes for phone and tablet layouts from one code base; background work
through the system's task APIs; privacy manifests and purpose strings for every protected resource a
requirement uses. iPad apps support multitasking sizes, pointer and keyboard; iPhone layouts may be a
reduced subset of the iPad and Mac app when the requirements say so.

**Both.** Design for interruption: state survives backgrounding and process death. Offline first where
a requirement allows. Touch targets at least 44 pt / 48 dp; dynamic text sizes; screen-reader labels.
Battery and data use are measured for every background feature.
