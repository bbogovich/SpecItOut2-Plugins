import Testing
@testable import {{ident}}Core

@MainActor @Test func greetingNamesTheApp() {
    #expect(AppModel().greeting == "{{name}}")
}
