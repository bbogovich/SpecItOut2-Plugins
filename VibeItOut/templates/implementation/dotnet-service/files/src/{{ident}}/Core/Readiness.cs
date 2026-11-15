namespace {{ident}}.Core;

/// <summary>Domain logic: no ASP.NET Core types, so it is tested without a host (policy impl-server).</summary>
public static class Readiness
{
    /// <summary>Whether the service's dependencies (database, cache) are usable.</summary>
    public static bool IsReady() => true;
}
