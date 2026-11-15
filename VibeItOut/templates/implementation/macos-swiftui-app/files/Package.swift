// swift-tools-version:6.0
import PackageDescription

let package = Package(
    name: "{{ident}}",
    platforms: [.macOS(.v15)],
    targets: [
        .target(name: "{{ident}}Core", path: "Sources/{{ident}}Core"),
        .executableTarget(name: "{{ident}}", dependencies: ["{{ident}}Core"], path: "Sources/{{ident}}"),
        .testTarget(name: "{{ident}}CoreTests", dependencies: ["{{ident}}Core"], path: "Tests/{{ident}}CoreTests"),
    ]
)
