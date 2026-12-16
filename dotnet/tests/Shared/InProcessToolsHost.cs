using Carimbo.Agent;
using Carimbo.Tools;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.Configuration;
using Xunit;

namespace Carimbo.Tests.Shared;

/// <summary>The Tools host in process over the committed decision cases, and a toolbox on it.</summary>
internal sealed class InProcessToolsHost : IAsyncDisposable
{
    private readonly WebApplication _app;

    private InProcessToolsHost(WebApplication app)
    {
        _app = app;
        Http = app.GetTestClient();
    }

    public HttpClient Http { get; }

    public static string DecisionDirectory { get; } = Repo.PathOf("data", "decision");

    public static async Task<InProcessToolsHost> StartAsync()
    {
        var app = CarimboTools.CreateApp(
            [],
            configureServices: null,
            configureBuilder: builder =>
            {
                builder.WebHost.UseTestServer();
                builder.Configuration.AddInMemoryCollection(
                [
                    new KeyValuePair<string, string?>(CarimboTools.CasesDirectoryKey, DecisionDirectory),
                ]);
            });
        await app.StartAsync(TestContext.Current.CancellationToken);
        return new InProcessToolsHost(app);
    }

    public McpAgentToolbox Toolbox(TimeSpan? callTimeout = null) =>
        new(new Uri("http://localhost/mcp"), Http, callTimeout);

    public async ValueTask DisposeAsync()
    {
        Http.Dispose();
        await _app.StopAsync(TestContext.Current.CancellationToken);
        await _app.DisposeAsync();
    }
}
