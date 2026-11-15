// swift-tools-version:6.0
import PackageDescription

// One codebase for macOS (primary), iPadOS and iPhone. The core has no SwiftUI import and is tested
// headless; the app target is shared, with platform files under Sources/{{ident}}/macOS and /iOS.
let package = Package(
    name: "{{ident}}",
    platforms: [.macOS(.v15), .iOS(.v18)],
    products: [.library(name: "{{ident}}Core", targets: ["{{ident}}Core"])],
    targets: [
        .target(name: "{{ident}}Core", path: "Sources/{{ident}}Core"),
        .executableTarget(name: "{{ident}}", dependencies: ["{{ident}}Core"], path: "Sources/{{ident}}"),
        .testTarget(name: "{{ident}}CoreTests", dependencies: ["{{ident}}Core"], path: "Tests/{{ident}}CoreTests"),
    ]
)
