#if os(macOS)
import SwiftUI
import {{ident}}Core

/// macOS-only scenes (Settings, menu commands). The shared App calls in with a one-line #if hook.
enum PlatformScenes {
    static func settings(model: AppModel) -> some Scene {
        Settings { Text("Settings").padding() }
    }
}
#endif
