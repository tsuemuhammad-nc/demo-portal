using System.Reflection;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.AspNetCore.Authentication.OpenIdConnect;
using Microsoft.Identity.Web;
using Microsoft.Identity.Web.UI;
using TsmDemoPortal;

var builder = WebApplication.CreateBuilder(args);
var missing = AuthSettings.Missing(builder.Configuration);

if (missing.Count == 0)
{
    builder.Services.AddAuthentication(OpenIdConnectDefaults.AuthenticationScheme)
        .AddMicrosoftIdentityWebApp(builder.Configuration.GetSection("AzureAd"));
    builder.Services.Configure<OpenIdConnectOptions>(OpenIdConnectDefaults.AuthenticationScheme, options =>
    {
        options.Scope.Clear();
        foreach (var scope in AuthSettings.Scopes(builder.Configuration)) options.Scope.Add(scope);
    });
}
else if (builder.Environment.IsDevelopment())
{
    // No tenant yet: the site still runs on a laptop, and pages that need sign-in go back to the home page.
    builder.Services.AddAuthentication(CookieAuthenticationDefaults.AuthenticationScheme)
        .AddCookie(options => options.LoginPath = "/");
}
else
{
    // Fail loudly: better to stop here than to run in Test or Production with broken sign-in.
    throw new InvalidOperationException(
        $"Sign-in isn't configured for {builder.Environment.EnvironmentName}. Set these environment variables: {string.Join(", ", missing)}");
}

builder.Services.AddAuthorization();
builder.Services.AddRazorPages().AddMicrosoftIdentityUI();

var app = builder.Build();

if (!app.Environment.IsDevelopment())
{
    app.UseExceptionHandler("/Error");
    app.UseHsts();
}
app.UseHttpsRedirection();
app.UseStaticFiles();
app.UseRouting();
app.UseAuthentication();
app.UseAuthorization();
app.MapRazorPages();
app.MapControllers();         // the sign-in and sign-out addresses from Microsoft.Identity.Web.UI

// The pipeline calls this after each deployment to prove which build is running where.
app.MapGet("/health", (IHostEnvironment env) => new { status = "ok", environment = env.EnvironmentName, version = BuildInfo.Version });

app.Run();

public partial class Program;

public static class BuildInfo
{
    /// <summary>Set by the pipeline: build number + commit.</summary>
    public static string Version { get; } =
        typeof(BuildInfo).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion ?? "unknown";
}
