import Foundation
import Observation

/// Domain state and logic for every platform: no SwiftUI or UIKit/AppKit import, so it is tested without
/// a UI (policy impl-app). Platform differences belong in the app target, never here.
@MainActor @Observable
public final class AppModel {
    public private(set) var greeting = "{{name}}"
    public private(set) var items: [String] = []

    public init() {}

    public func add(_ item: String) {
        let trimmed = item.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return }
        items.append(trimmed)
    }
}
