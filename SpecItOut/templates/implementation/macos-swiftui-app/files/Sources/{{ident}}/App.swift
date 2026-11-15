import SwiftUI
import {{ident}}Core

@main
struct {{ident}}App: App {
    // A constant, not @State: the model is an @Observable reference that lives as long as the app, and the
    // SwiftUI @State macro needs Xcode's toolchain (the Command Line Tools lack its plugin).
    private let model = AppModel()
    var body: some Scene {
        WindowGroup { ContentView(model: model) }
    }
}
