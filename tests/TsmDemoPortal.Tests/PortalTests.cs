using System.Net;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.Extensions.Configuration;

namespace TsmDemoPortal.Tests;

public class PortalTests
{
    // Made up. Real values never belong in the repo, not even in tests.
    private static readonly Dictionary<string, string> FakeAuth = new()
    {
        ["AzureAd:Instance"] = "https://contoso.ciamlogin.com/",
        ["AzureAd:Domain"] = "contoso.onmicrosoft.com",
        ["AzureAd:TenantId"] = Guid.NewGuid().ToString(),
        ["AzureAd:ClientId"] = Guid.NewGuid().ToString(),
    };

    private static HttpClient Start(string environment, Dictionary<string, string>? settings = null) =>
        new WebApplicationFactory<Program>().WithWebHostBuilder(web =>
        {
            web.UseEnvironment(environment);
            foreach (var (key, value) in settings ?? []) web.UseSetting(key, value);
        }).CreateClient(new() { AllowAutoRedirect = false, BaseAddress = new("https://localhost") });

    [Theory]
    [InlineData("Test")]
    [InlineData("Production")]
    public async Task Same_app_runs_in_each_environment_once_configured(string environment)
    {
        var health = await Start(environment, FakeAuth).GetStringAsync("/health");
        Assert.Contains($"\"environment\":\"{environment}\"", health);
    }

    [Theory]
    [InlineData("Test")]
    [InlineData("Production")]
    public void Refuses_to_start_without_sign_in_settings(string environment)
    {
        var error = Assert.Throws<InvalidOperationException>(() => Start(environment));
        Assert.Contains("AzureAd__ClientId", error.Message);
    }

    [Fact]
    public async Task Runs_on_a_laptop_with_no_tenant()
    {
        var client = Start("Development");
        Assert.Contains("Not set up", await client.GetStringAsync("/"));
        Assert.Equal(HttpStatusCode.Redirect, (await client.GetAsync("/Profile")).StatusCode);     // still needs sign-in
    }

    [Fact]
    public void Placeholders_count_as_missing()
    {
        var config = new ConfigurationBuilder().AddInMemoryCollection(FakeAuth!).Build();
        Assert.Empty(AuthSettings.Missing(config));
        config["AzureAd:ClientId"] = "__TEST_CLIENT_ID__";
        Assert.Equal(["AzureAd__ClientId"], AuthSettings.Missing(config));
    }
}
