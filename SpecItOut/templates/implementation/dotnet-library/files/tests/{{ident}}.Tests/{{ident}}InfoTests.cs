namespace {{ident}}.Tests;

public class {{ident}}InfoTests
{
    [Fact]
    public void DescribesItself() => Assert.Equal("{{name}}", new {{ident}}Info().Describe());
}
