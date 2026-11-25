import Testing
import {{ident}}   // integration tests use the public API exactly as the reference app does

@Test func referenceUsageWorks() { #expect(!{{ident}}().describe().isEmpty) }
