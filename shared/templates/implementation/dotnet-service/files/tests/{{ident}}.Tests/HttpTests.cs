using System.Net;
using Microsoft.AspNetCore.Mvc.Testing;
using {{ident}}.Core;
using Xunit;

namespace {{ident}}.Tests;

/// <summary>The HTTP interface through the real middleware pipeline, in memory.</summary>
public sealed class HttpTests(WebApplicationFactory<Program> factory) : IClassFixture<WebApplicationFactory<Program>>
{
    private readonly HttpClient _client = factory.CreateClient(new() { BaseAddress = new Uri("https://localhost") });

    [Fact]
    public async Task HealthIsOkWithSecurityHeaders()
    {
        var r = await _client.GetAsync("/health", TestContext.Current.CancellationToken);
        Assert.Equal(HttpStatusCode.OK, r.StatusCode);
        Assert.Equal("nosniff", r.Headers.GetValues("X-Content-Type-Options").Single());
        Assert.True(r.Headers.Contains("Content-Security-Policy"));
    }

    [Fact]
    public async Task ReadyReportsReadiness()
    {
        var r = await _client.GetAsync("/ready", TestContext.Current.CancellationToken);
        Assert.Equal(HttpStatusCode.OK, r.StatusCode);
    }

    [Fact]
    public async Task UnknownPathIsNotFound()
    {
        var r = await _client.GetAsync("/nope", TestContext.Current.CancellationToken);
        Assert.Equal(HttpStatusCode.NotFound, r.StatusCode);
    }

    [Fact]
    public void CoreIsTestableWithoutAHost() => Assert.True(Readiness.IsReady());
}
