import SwiftUI
import {{ident}}Core

@main
struct {{ident}}App: App {
    // A constant, not @State: the @Observable model lives as long as the app (and @State needs Xcode's
    // macro plugin, which the Command Line Tools lack).
    private let model = AppModel()

    var body: some Scene {
        WindowGroup { ContentView(model: model) }
        #if os(macOS)
        PlatformScenes.settings(model: model)
        #endif
    }
}
