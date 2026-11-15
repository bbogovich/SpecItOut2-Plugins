namespace {{ident}}.Reference.Tests;

// Integration tests: the public API exactly as the reference application uses it.
public class ReferenceIntegrationTests
{
    [Fact]
    public void ReferenceUsageWorks() => Assert.False(string.IsNullOrEmpty(new {{ident}}.{{ident}}Info().Describe()));
}
