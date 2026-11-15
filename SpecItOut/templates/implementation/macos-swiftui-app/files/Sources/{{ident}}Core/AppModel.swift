import Observation

/// Domain state and logic: no SwiftUI import, so it is tested without a UI (policy impl-app).
@MainActor @Observable
public final class AppModel {
    public private(set) var greeting = "{{name}}"
    public init() {}
}
