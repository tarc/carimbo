using System.Net;
using System.Net.Sockets;
using System.Text.Json.Nodes;
using Carimbo.Llm;
using Microsoft.Extensions.DependencyInjection;
using Xunit;
using static Carimbo.Api.Tests.DecisionEndpointTests;
using static Carimbo.Api.Tests.EvalEndpointTests;

namespace Carimbo.Api.Tests;

/// <summary>
/// The replay-only Api (D-11, D-12, D-13): <c>Llm:Replay</c> registers a gateway that cannot reach a provider, reads no
/// provider key, serves recorded answers from a locked read_only cache and says so on <c>GET /eval/mode</c>.
/// </summary>
public class ReplayModeTests
{
    private const string ExtractionRoute = "/eval/extractions";
    private const string GatewayLine = "model gateway: replay-only (no provider key is read)";

    // Strings that look like nothing a provider issues: a test must never hold a real key, or anything shaped like one.
    private const string NotAKey = "replay-test-not-a-provider-key";

    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    // ---------------------------------------------------------------- recorded answers are replayed

    [Fact]
    public async Task A_recorded_answer_is_replayed_with_the_same_outcome_and_no_provider_attempt()
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-replay-");
        try
        {
            var calls = new EvalEndpointTests.Counter();
            JsonNode recorded;
            await using (var recorder = await TestHost.StartAsync(
                "Development", Key, CountingGateway(calls), CacheConfig(directory.FullName, "read_write")))
            {
                recorded = await ReadJsonAsync(await recorder.PostAsync(Body(), Key));
            }

            JsonNode replayed;
            await using (var replay = await TestHost.StartAsync("Development", Key, gateway: null, ReplayConfig(directory.FullName)))
            {
                replayed = await ReadJsonAsync(await replay.PostAsync(Body(), Key));

                Assert.Contains(replay.Logs.Messages, m => m.Contains(GatewayLine));
                Assert.DoesNotContain(replay.Logs.Messages, m => m.Contains("model gateway: anthropic"));
                Assert.Contains(replay.Logs.Messages, m => m.Contains($"response cache: read_only at {directory.FullName} (replay)"));
            }

            Assert.Equal(1, calls.Value);
            Assert.Equal("success", (string?)recorded["outcome"]!["status"]);
            Assert.Equal("success", (string?)replayed["outcome"]!["status"]);
            Assert.Equal(recorded["outcome"]!["invoice"]!.ToJsonString(), replayed["outcome"]!["invoice"]!.ToJsonString());
            foreach (var attempt in replayed["attempts"]!.AsArray())
            {
                Assert.Equal("hit", (string?)attempt!["cache"]!["status"]);
                Assert.Equal(0, (int?)attempt["http_attempts"]);
            }
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    [Fact]
    public async Task A_refusal_recorded_in_read_write_is_replayed_as_refused_with_the_same_stop_detail()
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-replay-");
        try
        {
            var refusing = new ScriptedGateway(_ => Task.FromResult(
                Response(ValidInvoiceJson(), LlmStopReason.Refusal, "policy")));
            JsonNode recorded;
            await using (var recorder = await TestHost.StartAsync(
                "Development", Key, refusing, CacheConfig(directory.FullName, "read_write")))
            {
                recorded = await ReadJsonAsync(await recorder.PostAsync(Body(), Key));
            }

            JsonNode replayed;
            await using (var replay = await TestHost.StartAsync("Development", Key, gateway: null, ReplayConfig(directory.FullName)))
            {
                replayed = await ReadJsonAsync(await replay.PostAsync(Body(), Key));
            }

            Assert.Equal("refused", (string?)recorded["outcome"]!["status"]);
            Assert.Equal("refused", (string?)replayed["outcome"]!["status"]);
            Assert.Equal("refused", (string?)replayed["outcome"]!["failure"]!["kind"]);
            Assert.Equal("policy", (string?)replayed["outcome"]!["failure"]!["message"]);
            Assert.Equal(
                recorded["outcome"]!["failure"]!.ToJsonString(),
                replayed["outcome"]!["failure"]!.ToJsonString());
            Assert.Equal("hit", (string?)replayed["attempts"]![0]!["cache"]!["status"]);
            Assert.Equal(0, (int?)replayed["attempts"]![0]!["http_attempts"]);
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    [Fact]
    public async Task The_mode_endpoint_says_replay_on_a_replay_host_and_live_otherwise()
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-replay-");
        try
        {
            await using (var replay = await TestHost.StartAsync("Development", Key, gateway: null, ReplayConfig(directory.FullName)))
            {
                var response = await replay.Client.GetAsync("/eval/mode", Ct);

                Assert.Equal(HttpStatusCode.OK, response.StatusCode);
                Assert.Equal("replay", (string?)(await ReadJsonAsync(response))["mode"]);
            }

            await using (var live = await TestHost.StartAsync(
                "Development", Key, new ScriptedGateway(), CacheConfig(directory.FullName, "read_write")))
            {
                var response = await live.Client.GetAsync("/eval/mode", Ct);

                Assert.Equal(HttpStatusCode.OK, response.StatusCode);
                Assert.Equal("live", (string?)(await ReadJsonAsync(response))["mode"]);
            }
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    // ---------------------------------------------------------------- no provider call is possible (D-12)

    [Fact]
    public async Task A_missing_fixture_is_a_cache_miss_and_no_connection_reaches_the_provider_with_a_key_present()
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-replay-");
        var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        try
        {
            var port = ((IPEndPoint)listener.LocalEndpoint).Port;
            var config = ReplayConfig(directory.FullName);
            config["Llm:Anthropic:BaseUrl"] = $"http://127.0.0.1:{port}";

            await using var replay = await TestHost.StartAsync("Development", Key, gateway: null, config);

            var response = await replay.PostAsync(Body(), Key);
            var json = await ReadJsonAsync(response);

            Assert.Equal(HttpStatusCode.OK, response.StatusCode);
            Assert.Equal("infrastructure_failure", (string?)json["outcome"]!["status"]);
            Assert.Equal("cache_miss", (string?)json["outcome"]!["failure"]!["kind"]);

            // A connection that had been opened would sit in the listener's backlog even if nobody accepted it.
            Assert.False(listener.Pending());
            Assert.DoesNotContain(replay.Logs.Messages, m => m.Contains("model gateway: anthropic"));
        }
        finally
        {
            listener.Stop();
            directory.Delete(recursive: true);
        }
    }

    [Fact]
    public async Task A_decision_whose_first_model_step_has_no_fixture_is_a_cache_miss_with_no_decision_and_no_connection_with_a_key_present()
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-replay-");
        var listener = new TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        try
        {
            var port = ((IPEndPoint)listener.LocalEndpoint).Port;
            var config = ReplayConfig(directory.FullName);
            config["Llm:Anthropic:BaseUrl"] = $"http://127.0.0.1:{port}";

            await using var tools = await InProcessToolsHost.StartAsync();
            await using var replay = await DecisionHost.StartAsync("Development", Key, gateway: null, tools, config);

            var response = await replay.PostToAsync(DecisionEndpointTests.Route, DecisionBody("dc-001"), Key);
            var json = await ReadJsonAsync(response);

            Assert.Equal(HttpStatusCode.OK, response.StatusCode);
            Assert.Equal("infrastructure_failure", (string?)json["outcome"]!["status"]);
            Assert.Null(json["outcome"]!["decision"]);
            Assert.Equal("cache_miss", (string?)json["outcome"]!["failure"]!["kind"]);
            var step = Assert.Single(json["steps"]!.AsArray())!;
            Assert.Equal("cache_miss", (string?)step["failure"]!["kind"]);

            // A connection that had been opened would sit in the listener's backlog even if nobody accepted it.
            Assert.False(listener.Pending());
            Assert.Contains(replay.Logs.Messages, m => m.Contains(GatewayLine));
            Assert.DoesNotContain(replay.Logs.Messages, m => m.Contains("model gateway: anthropic"));
        }
        finally
        {
            listener.Stop();
            directory.Delete(recursive: true);
        }
    }

    // ---------------------------------------------------------------- the cache mode is locked (T-06-13)

    [Theory]
    [InlineData("read_write")]
    [InlineData("refresh")]
    [InlineData("off")]
    public async Task A_cache_mode_other_than_read_only_is_a_400_on_the_extraction_route(string mode)
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-replay-");
        try
        {
            await using var replay = await TestHost.StartAsync("Development", Key, gateway: null, ReplayConfig(directory.FullName));

            var response = await replay.PostToAsync(ExtractionRoute, Body(mutate: o => o["overrides"] = CacheModeOverride(mode)), Key);
            var text = await response.Content.ReadAsStringAsync(Ct);

            Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
            Assert.Contains("overrides.cache_mode", text);
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    [Theory]
    [InlineData("read_write")]
    [InlineData("refresh")]
    [InlineData("off")]
    public async Task A_cache_mode_other_than_read_only_is_a_400_on_the_decision_route(string mode)
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-replay-");
        try
        {
            await using var tools = await InProcessToolsHost.StartAsync();
            await using var replay = await DecisionHost.StartAsync(
                "Development", Key, gateway: null, tools, ReplayConfig(directory.FullName));

            var response = await replay.PostToAsync(
                DecisionEndpointTests.Route,
                DecisionBody("dc-001", o => o["overrides"] = CacheModeOverride(mode)),
                Key);
            var text = await response.Content.ReadAsStringAsync(Ct);

            Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
            Assert.Contains("overrides.cache_mode", text);
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    [Fact]
    public async Task Read_only_and_an_absent_cache_mode_are_accepted_on_both_routes()
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-replay-");
        try
        {
            await using var tools = await InProcessToolsHost.StartAsync();
            await using var replay = await DecisionHost.StartAsync(
                "Development", Key, gateway: null, tools, ReplayConfig(directory.FullName));

            var explicitExtraction = await replay.PostToAsync(
                ExtractionRoute, Body(mutate: o => o["overrides"] = CacheModeOverride("read_only")), Key);
            var absentExtraction = await replay.PostToAsync(ExtractionRoute, Body(), Key);
            var explicitDecision = await replay.PostToAsync(
                DecisionEndpointTests.Route,
                DecisionBody("dc-001", o => o["overrides"] = CacheModeOverride("read_only")),
                Key);
            var absentDecision = await replay.PostToAsync(DecisionEndpointTests.Route, DecisionBody("dc-001"), Key);

            Assert.Equal(HttpStatusCode.OK, explicitExtraction.StatusCode);
            Assert.Equal(HttpStatusCode.OK, absentExtraction.StatusCode);
            Assert.Equal(HttpStatusCode.OK, explicitDecision.StatusCode);
            Assert.Equal(HttpStatusCode.OK, absentDecision.StatusCode);
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    // ---------------------------------------------------------------- startup refusals

    [Fact]
    public async Task Replay_with_a_host_registered_gateway_fails_startup()
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-replay-");
        try
        {
            var error = await Assert.ThrowsAsync<InvalidOperationException>(() => TestHost.StartAsync(
                "Development", Key, new ScriptedGateway(), ReplayConfig(directory.FullName)));

            Assert.Contains("Llm:Replay", error.Message);
            Assert.Contains("ILlmGateway", error.Message);
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    [Fact]
    public async Task Replay_with_no_cache_directory_fails_startup_and_creates_nothing()
    {
        var defaultDirectory = Path.GetFullPath(".cache/llm");
        var existedBefore = Directory.Exists(defaultDirectory);

        // Naming the mode with a blank value keeps the test host from switching the cache off for us.
        var config = new Dictionary<string, string?> { ["Llm:Replay"] = "true", ["Llm:Cache:Mode"] = string.Empty };

        var error = await Assert.ThrowsAsync<InvalidOperationException>(
            () => TestHost.StartAsync("Development", Key, gateway: null, config));

        Assert.Contains("Llm:Cache:Directory", error.Message);
        Assert.Equal(existedBefore, Directory.Exists(defaultDirectory));
    }

    [Fact]
    public async Task Replay_with_a_cache_directory_that_does_not_exist_fails_startup_and_does_not_create_it()
    {
        var missing = Path.Combine(Path.GetTempPath(), $"carimbo-replay-missing-{Guid.NewGuid():N}");

        var error = await Assert.ThrowsAsync<InvalidOperationException>(
            () => TestHost.StartAsync("Development", Key, gateway: null, ReplayConfig(missing)));

        Assert.Contains("Llm:Cache:Directory", error.Message);
        Assert.False(Directory.Exists(missing));
    }

    [Theory]
    [InlineData("read_write")]
    [InlineData("refresh")]
    [InlineData("off")]
    public async Task Replay_with_a_cache_mode_other_than_read_only_fails_startup(string mode)
    {
        var missing = Path.Combine(Path.GetTempPath(), $"carimbo-replay-missing-{Guid.NewGuid():N}");
        var config = ReplayConfig(missing);
        config["Llm:Cache:Mode"] = mode;

        var error = await Assert.ThrowsAsync<InvalidOperationException>(
            () => TestHost.StartAsync("Development", Key, gateway: null, config));

        Assert.Contains("Llm:Cache:Mode", error.Message);
        Assert.False(Directory.Exists(missing));
    }

    [Fact]
    public async Task Replay_accepts_an_explicit_read_only_mode()
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-replay-");
        try
        {
            var config = ReplayConfig(directory.FullName);
            config["Llm:Cache:Mode"] = "read_only";

            await using var replay = await TestHost.StartAsync("Development", Key, gateway: null, config);

            var settings = replay.App.Services.GetRequiredService<LlmCacheSettings>();
            Assert.Equal(LlmCacheMode.ReadOnly, settings.DefaultMode);
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    [Theory]
    [InlineData("Production")]
    [InlineData("Staging")]
    public async Task Replay_outside_development_and_eval_fails_startup(string environment)
    {
        var missing = Path.Combine(Path.GetTempPath(), $"carimbo-replay-missing-{Guid.NewGuid():N}");

        var error = await Assert.ThrowsAsync<InvalidOperationException>(
            () => TestHost.StartAsync(environment, Key, gateway: null, ReplayConfig(missing)));

        Assert.Contains("Llm:Replay", error.Message);
        Assert.Contains(environment, error.Message);
        Assert.False(Directory.Exists(missing));
    }

    // ---------------------------------------------------------------- support

    private static Dictionary<string, string?> ReplayConfig(string directory) => new()
    {
        ["Llm:Replay"] = "true",
        ["Llm:Cache:Directory"] = directory,
        ["CARIMBO_ANTHROPIC_API_KEY"] = NotAKey,
        ["ANTHROPIC_API_KEY"] = NotAKey,
    };

    private static JsonObject CacheModeOverride(string mode) => new() { ["cache_mode"] = mode };
}
