using System.Threading.RateLimiting;
using Microsoft.AspNetCore.Diagnostics.HealthChecks;
using Microsoft.Extensions.Diagnostics.HealthChecks;
using {{ident}}.Core;

var builder = WebApplication.CreateBuilder(args);

// One JSON object per line on stdout; never log headers, bodies or query strings (they carry secrets).
builder.Logging.ClearProviders();
builder.Logging.AddJsonConsole(o => o.IncludeScopes = true);

// Request limits and timeouts (configuration overrides through {{ident}}__* environment variables).
var maxBody = builder.Configuration.GetValue<long?>("{{ident}}:MaxBodyBytes") ?? 1024 * 1024;
builder.WebHost.ConfigureKestrel(k =>
{
    k.AddServerHeader = false;
    k.Limits.MaxRequestBodySize = maxBody;
    k.Limits.RequestHeadersTimeout = TimeSpan.FromSeconds(5);
    k.Limits.KeepAliveTimeout = TimeSpan.FromSeconds(60);
});
builder.Services.AddRequestTimeouts(o => o.DefaultPolicy = new() { Timeout = TimeSpan.FromSeconds(10) });

// Errors as RFC 9457 ProblemDetails, without stack traces outside Development.
builder.Services.AddProblemDetails();

// Built-in rate limiter: a fixed window per client address; tune per endpoint as requirements say.
builder.Services.AddRateLimiter(o =>
{
    o.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
    o.GlobalLimiter = PartitionedRateLimiter.Create<HttpContext, string>(ctx =>
        RateLimitPartition.GetFixedWindowLimiter(ctx.Connection.RemoteIpAddress?.ToString() ?? "unknown",
            _ => new FixedWindowRateLimiterOptions { PermitLimit = 100, Window = TimeSpan.FromSeconds(10) }));
});

builder.Services.AddHealthChecks()
    .AddCheck("ready", () => Readiness.IsReady() ? HealthCheckResult.Healthy() : HealthCheckResult.Unhealthy(),
              tags: ["ready"]);
builder.Services.AddHsts(o => { o.MaxAge = TimeSpan.FromDays(730); o.IncludeSubDomains = true; });

var app = builder.Build();

app.UseExceptionHandler();
app.UseStatusCodePages();
if (!app.Environment.IsDevelopment())
{
    app.UseHsts();
}
// Behind a TLS-terminating proxy, configure ForwardedHeaders first; otherwise redirect to HTTPS here.
app.UseHttpsRedirection();
app.Use(async (ctx, next) =>
{
    var h = ctx.Response.Headers;
    h.ContentSecurityPolicy = "default-src 'none'; frame-ancestors 'none'";
    h.XContentTypeOptions = "nosniff";
    h["Referrer-Policy"] = "no-referrer";
    h["Cross-Origin-Opener-Policy"] = "same-origin";
    h.CacheControl = "no-store";
    await next();
});
app.UseRateLimiter();
app.UseRequestTimeouts();
// Browser form posts: add builder.Services.AddAntiforgery() and app.UseAntiforgery() with the first form.
// Realtime rooms: SignalR is built in (AddSignalR / MapHub); authenticate the connection, not just the page.

app.MapHealthChecks("/health", new HealthCheckOptions { Predicate = _ => false });
app.MapHealthChecks("/ready", new HealthCheckOptions { Predicate = c => c.Tags.Contains("ready") });

app.Run();

/// <summary>The entry point type, visible to WebApplicationFactory in the tests.</summary>
public partial class Program;
