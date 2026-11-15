import SwiftUI
import {{ident}}Core

/// Shared UI. Layout adapts by available width, so the same view serves a Mac window, an iPad in any
/// multitasking size and an iPhone (reduced: fewer columns, no inspector).
struct ContentView: View {
    let model: AppModel

    var body: some View {
        NavigationSplitView {
            List(model.items, id: \.self) { Text($0) }
                .navigationTitle(model.greeting)
        } detail: {
            Text(model.greeting)
                .font(.largeTitle)
                .accessibilityAddTraits(.isHeader)
        }
    }
}
