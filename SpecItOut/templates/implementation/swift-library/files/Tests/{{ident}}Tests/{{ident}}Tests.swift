import Testing
@testable import {{ident}}

@Test func describesItself() { #expect({{ident}}().describe() == "{{name}}") }
