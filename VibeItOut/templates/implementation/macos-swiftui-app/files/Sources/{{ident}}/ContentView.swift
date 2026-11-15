import SwiftUI
import {{ident}}Core

struct ContentView: View {
    let model: AppModel
    var body: some View {
        Text(model.greeting).padding()
    }
}
