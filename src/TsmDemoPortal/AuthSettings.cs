namespace TsmDemoPortal;

/// <summary>Reads the sign-in settings and says which ones still hold a placeholder like __TEST_CLIENT_ID__.</summary>
public static class AuthSettings
{
    private static readonly string[] Required = ["Instance", "Domain", "TenantId", "ClientId"];

    public static List<string> Missing(IConfiguration config) =>
        Required.Where(key => config[$"AzureAd:{key}"] is not { Length: > 0 } value || value.Contains("__"))
                .Select(key => $"AzureAd__{key}")          // the environment variable that sets it
                .ToList();

    public static string[] Scopes(IConfiguration config) => config.GetSection("AuthContract:Scopes").Get<string[]>() ?? [];

    public static string[] TokenClaims(IConfiguration config) => config.GetSection("AuthContract:TokenClaims").Get<string[]>() ?? [];
}
