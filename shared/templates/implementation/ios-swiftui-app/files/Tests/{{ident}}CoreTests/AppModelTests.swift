import Testing
@testable import {{ident}}Core

@MainActor @Test func greetingNamesTheApp() {
    #expect(AppModel().greeting == "{{name}}")
}

@MainActor @Test func blankItemsAreIgnored() {
    let model = AppModel()
    model.add("  ")
    model.add(" First ")
    #expect(model.items == ["First"])
}
