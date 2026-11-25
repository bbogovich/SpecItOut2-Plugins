# tools

Standard-library Python helpers. The Xcode project for iOS/iPadOS device builds, signing and
distribution is generated here by `generate_xcodeproj.py` (the established practice: the project file is
an output, the package is the source). Add it when signing starts; until then `swift build` and
`swift test` cover the core and check that the shared UI compiles.
