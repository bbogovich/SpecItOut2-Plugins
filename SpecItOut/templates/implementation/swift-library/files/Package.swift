// swift-tools-version:6.0
import PackageDescription

let package = Package(
    name: "{{ident}}",
    platforms: [.macOS(.v15), .iOS(.v18)],
    products: [.library(name: "{{ident}}", targets: ["{{ident}}"])],
    targets: [
        .target(name: "{{ident}}", path: "Sources/{{ident}}"),
        .testTarget(name: "{{ident}}Tests", dependencies: ["{{ident}}"], path: "Tests/{{ident}}Tests"),
        // The reference application consumes only the public API, as an application would.
        .executableTarget(name: "{{ident}}Reference", dependencies: ["{{ident}}"], path: "ReferenceApp/Sources"),
        .testTarget(name: "{{ident}}ReferenceTests", dependencies: ["{{ident}}"], path: "ReferenceApp/Tests"),
    ]
)
