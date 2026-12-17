using System.ComponentModel;
using Carimbo.Decisions;
using Carimbo.Domain;
using Carimbo.Llm;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using ModelContextProtocol;
using ModelContextProtocol.AspNetCore;
using ModelContextProtocol.Protocol;
using ModelContextProtocol.Server;
using Xunit;

namespace Carimbo.Agent.Tests;

/// <summary>
/// The failure handling of <see cref="McpAgentToolbox"/> against a real MCP session, and the redaction of model-chosen
/// strings in the response (AGT-03, T-03.1-25, T-03.1-34). These are the places where model-controlled text meets the
/// record and the traces.
/// </summary>
public class AgentToolboxFaultTests
{
    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private static readonly TimeSpan ShortTimeout = TimeSpan.FromMilliseconds(500);

    // What the other real-session tests here connect with: long enough that a cold start never trips it.
    private static readonly TimeSpan GenerousTimeout = TimeSpan.FromSeconds(30);

    // Deliberately shorter than GenerousTimeout.
    private static readonly TimeSpan OverrunGuard = TimeSpan.FromSeconds(10);

    // A budget that never fires leaves this guard to fire. A caller cancellation propagates as OperationCanceledException
    // rather than AgentToolException, so the test fails in 10 s instead of passing slowly on the wrong budget.
    private static CancellationTokenSource Guard()
    {
        var guard = CancellationTokenSource.CreateLinkedTokenSource(Ct);
        guard.CancelAfter(OverrunGuard);
        return guard;
    }

    [Fact]
    public async Task A_tool_that_outlives_the_call_timeout_is_a_timeout_on_the_real_session()
    {
        await using var server = await FaultServer.StartAsync();
        await using var session = await server.Toolbox(ShortTimeout, GenerousTimeout).ConnectAsync(Ct);
        using var guard = Guard();

        var ex = await Assert.ThrowsAsync<AgentToolException>(() => session.CallAsync("slow_tool", "{}", guard.Token));

        Assert.Equal("timeout", ex.ErrorKind);
        Assert.DoesNotContain("slow_tool", ex.Message, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_host_that_outlives_the_connect_timeout_is_a_timeout_even_with_a_longer_call_timeout()
    {
        using var http = new HttpClient(new SilentHandler());
        var toolbox = new McpAgentToolbox(new Uri("http://localhost/mcp"), http, GenerousTimeout, ShortTimeout);
        using var guard = Guard();

        var ex = await Assert.ThrowsAsync<AgentToolException>(() => toolbox.ConnectAsync(guard.Token));

        Assert.Equal("timeout", ex.ErrorKind);
    }

    [Fact]
    public async Task Without_a_connect_timeout_the_call_timeout_bounds_the_connect()
    {
        using var http = new HttpClient(new SilentHandler());
        var toolbox = new McpAgentToolbox(new Uri("http://localhost/mcp"), http, ShortTimeout);
        using var guard = Guard();

        var ex = await Assert.ThrowsAsync<AgentToolException>(() => toolbox.ConnectAsync(guard.Token));

        Assert.Equal("timeout", ex.ErrorKind);
    }

    [Fact]
    public async Task A_caller_cancellation_on_the_real_session_is_not_mapped_to_a_tool_failure()
    {
        await using var server = await FaultServer.StartAsync();
        await using var session = await server.Toolbox(TimeSpan.FromSeconds(30)).ConnectAsync(Ct);
        using var cancel = CancellationTokenSource.CreateLinkedTokenSource(Ct);
        cancel.CancelAfter(TimeSpan.FromMilliseconds(200));

        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => session.CallAsync("slow_tool", "{}", cancel.Token));
    }

    [Theory]
    [InlineData("[1]")]
    [InlineData("\"text\"")]
    [InlineData("null")]
    [InlineData("{oops")]
    [InlineData("")]
    public async Task Arguments_that_are_not_a_json_object_are_invalid_arguments_before_any_call(string arguments)
    {
        await using var host = await InProcessToolsHost.StartAsync();
        await using var session = await host.Toolbox().ConnectAsync(Ct);

        var ex = await Assert.ThrowsAsync<AgentToolException>(() => session.CallAsync("get_policy", arguments, Ct));

        Assert.Equal("invalid_arguments", ex.ErrorKind);
        Assert.DoesNotContain("oops", ex.Message, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_tool_error_text_longer_than_the_limit_is_clipped_to_the_limit()
    {
        await using var server = await FaultServer.StartAsync();
        await using var session = await server.Toolbox(TimeSpan.FromSeconds(30)).ConnectAsync(Ct);

        var result = await session.CallAsync("long_error", "{}", Ct);

        Assert.True(result.IsError);
        Assert.Equal("is_error", result.ErrorKind);
        Assert.Equal(McpAgentToolbox.MaxErrorLength, result.ErrorMessage!.Length);
    }

    [Fact]
    public async Task A_model_invented_tool_name_is_clipped_in_the_record_and_never_reaches_the_response_reason()
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var name = "invented_" + new string('z', 191);
        Assert.Equal(200, name.Length);
        var model = new ScriptedGateway((_, request) => Scripts.ToolUse(request, new LlmToolCall("toolu_01", name, "{\"case_id\":\"dc-001\"}")));
        var runner = new AgentRunner(model, host.Toolbox(), new AgentSettings(), AgentContract.Default);

        var result = await runner.DecideAsync("dc-001", AgentOverrides.None, Ct);

        Assert.Equal("unknown_tool", result.ToolFailure!.ErrorKind);
        Assert.Equal(64, result.ToolFailure.Tool.Length);
        Assert.Equal(name[..64], result.ToolFailure.Tool);
        Assert.DoesNotContain("invented_", result.Decision!.Reason, StringComparison.Ordinal);
        Assert.DoesNotContain(result.ToolFailure.Tool, result.Decision.Reason, StringComparison.Ordinal);
        Assert.DoesNotContain(name, result.ToolFailure.ErrorMessage, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_host_that_serves_a_subset_of_the_catalog_is_refused_before_any_model_call()
    {
        await using var server = await GateServer.StartAsync(tools => tools.WithTools<PolicyOnlyTools>());
        var model = Scripts.Never();
        var runner = new AgentRunner(model, server.Toolbox(), new AgentSettings(), AgentContract.Default);

        var result = await runner.DecideAsync("dc-001", AgentOverrides.None, Ct);

        Assert.Equal(0, model.Calls);
        Assert.Equal(AgentDecidedBy.ToolFailure, result.DecidedBy);
        Assert.Equal("tools/list", result.ToolFailure!.Tool);
        Assert.Equal("protocol_error", result.ToolFailure.ErrorKind);
        foreach (var name in new[] { "get_extraction_status", "get_invoice", "get_validator_findings" })
        {
            Assert.Contains(name, result.ToolFailure.ErrorMessage, StringComparison.Ordinal);
        }
    }

    [Fact]
    public async Task A_tool_error_whose_last_kept_character_is_a_high_surrogate_is_clipped_before_it()
    {
        await using var server = await FaultServer.StartAsync();
        await using var session = await server.Toolbox(GenerousTimeout).ConnectAsync(Ct);
        var prefix = await MeasuredPrefixAsync(session, "surrogate_error", "pad", 0);

        // The astral character is a high surrogate at index 299 and its low surrogate at index 300.
        var result = await session.CallAsync("surrogate_error", $"{{\"pad\":{McpAgentToolbox.MaxErrorLength - 1 - prefix}}}", Ct);

        Assert.True(result.IsError);
        Assert.Equal(McpAgentToolbox.MaxErrorLength - 1, result.ErrorMessage!.Length);
        Assert.False(char.IsHighSurrogate(result.ErrorMessage[^1]));
    }

    [Fact]
    public async Task A_tool_error_of_exactly_the_limit_is_kept_whole()
    {
        await using var server = await FaultServer.StartAsync();
        await using var session = await server.Toolbox(GenerousTimeout).ConnectAsync(Ct);
        var prefix = await MeasuredPrefixAsync(session, "ascii_error", "length", 0);

        var result = await session.CallAsync("ascii_error", $"{{\"length\":{McpAgentToolbox.MaxErrorLength - prefix}}}", Ct);

        Assert.True(result.IsError);
        Assert.Equal(McpAgentToolbox.MaxErrorLength, result.ErrorMessage!.Length);
    }

    // What the MCP error path adds in front of the thrown text (it frames the text with the tool name, so the prefix is
    // per tool): the received text minus the thrown one. Fails loudly when the thrown text is not at the end, instead of
    // passing on a wrong boundary.
    private static async Task<int> MeasuredPrefixAsync(IAgentToolSession session, string tool, string argument, int argumentValue)
    {
        var probe = await session.CallAsync(tool, $"{{\"{argument}\":{argumentValue}}}", Ct);
        var text = probe.ErrorMessage!;
        var thrownLength = argumentValue + (tool == "surrogate_error" ? 2 : 0);
        Assert.True(
            text.Length >= thrownLength && (tool != "surrogate_error" || (char.IsHighSurrogate(text[^2]) && char.IsLowSurrogate(text[^1]))),
            "The MCP error path did not return the thrown text at the end, so the clip boundary cannot be placed.");
        return text.Length - thrownLength;
    }

    [Fact]
    public async Task A_host_that_serves_an_extra_tool_beside_the_catalog_is_refused_and_the_tool_is_named()
    {
        await using var server = await GateServer.StartAsync(tools => tools.WithTools<CatalogLookAlikeTools>());

        var ex = await Assert.ThrowsAsync<AgentToolException>(() => server.Toolbox().ConnectAsync(Ct));

        Assert.Equal("protocol_error", ex.ErrorKind);
        Assert.Contains("missing: none; unexpected: list_cases.", ex.Message, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_host_that_lists_no_tool_is_refused_naming_the_four_catalog_tools_in_ordinal_order()
    {
        await using var server = await GateServer.StartAsync(tools => tools.WithListToolsHandler((_, _) => ValueTask.FromResult(new ListToolsResult())));

        var ex = await Assert.ThrowsAsync<AgentToolException>(() => server.Toolbox().ConnectAsync(Ct));

        Assert.Equal("protocol_error", ex.ErrorKind);
        Assert.Contains("missing: get_extraction_status, get_invoice, get_policy, get_validator_findings; unexpected: none.", ex.Message, StringComparison.Ordinal);
    }

    [Fact]
    public async Task The_real_tools_host_serves_exactly_the_catalog_set_and_connects()
    {
        await using var host = await InProcessToolsHost.StartAsync();
        await using var session = await host.Toolbox().ConnectAsync(Ct);

        Assert.Equal(CaseToolCatalog.Names, session.Tools.Select(t => t.Name).ToArray());
    }

    [Fact]
    public async Task A_host_tool_name_is_clipped_to_64_characters_in_the_message_and_the_message_stays_within_the_limit()
    {
        var name = new string('n', 100);
        var tool = McpServerTool.Create(() => "{}", new McpServerToolCreateOptions { Name = name, ReadOnly = true });
        await using var server = await GateServer.StartAsync(tools => tools.WithTools([tool]));

        var ex = await Assert.ThrowsAsync<AgentToolException>(() => server.Toolbox().ConnectAsync(Ct));

        Assert.Equal("protocol_error", ex.ErrorKind);
        Assert.Contains($"unexpected: {name[..64]}.", ex.Message, StringComparison.Ordinal);
        Assert.DoesNotContain(name[..65], ex.Message, StringComparison.Ordinal);
        Assert.True(ex.Message.Length <= McpAgentToolbox.MaxErrorLength);
    }

    [Fact]
    public async Task A_host_tool_name_cut_inside_a_surrogate_pair_is_clipped_before_the_pair_and_the_message_stays_valid_text()
    {
        var name = new string('n', 63) + "\U0001F600" + "tail";
        // The SDK's own tool registration rejects such a name, so a hostile host is simulated with a raw listing.
        var listed = new Tool
        {
            Name = name,
            InputSchema = System.Text.Json.JsonSerializer.SerializeToElement(new { type = "object" }),
            Annotations = new ToolAnnotations { ReadOnlyHint = true },
        };
        await using var server = await GateServer.StartAsync(tools => tools.WithListToolsHandler((_, _) => ValueTask.FromResult(new ListToolsResult { Tools = [listed] })));

        var ex = await Assert.ThrowsAsync<AgentToolException>(() => server.Toolbox().ConnectAsync(Ct));

        Assert.Equal("protocol_error", ex.ErrorKind);
        Assert.Contains($"unexpected: {name[..63]}.", ex.Message, StringComparison.Ordinal);
        Assert.False(HasLoneSurrogate(ex.Message));
        _ = System.Text.Json.JsonSerializer.Serialize(ex.Message);
    }

    private static bool HasLoneSurrogate(string text)
    {
        for (var i = 0; i < text.Length; i++)
        {
            if (char.IsHighSurrogate(text[i]) && i + 1 < text.Length && char.IsLowSurrogate(text[i + 1]))
            {
                i++;
            }
            else if (char.IsSurrogate(text[i]))
            {
                return true;
            }
        }

        return false;
    }

    [Fact]
    public async Task A_host_that_lists_a_catalog_tool_twice_is_refused_naming_the_duplicate()
    {
        static Tool Listed(string name) => new()
        {
            Name = name,
            InputSchema = System.Text.Json.JsonSerializer.SerializeToElement(new { type = "object" }),
            Annotations = new ToolAnnotations { ReadOnlyHint = true },
        };

        var tools = CaseToolCatalog.Names.Append("get_policy").Select(Listed).ToList();
        await using var server = await GateServer.StartAsync(builder => builder.WithListToolsHandler((_, _) => ValueTask.FromResult(new ListToolsResult { Tools = tools })));

        var ex = await Assert.ThrowsAsync<AgentToolException>(() => server.Toolbox().ConnectAsync(Ct));

        Assert.Equal("protocol_error", ex.ErrorKind);
        Assert.Contains("missing: none; duplicated: get_policy; unexpected: none.", ex.Message, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_duplicate_is_still_named_when_many_long_unexpected_names_push_the_message_past_the_cut()
    {
        static Tool Listed(string name) => new()
        {
            Name = name,
            InputSchema = System.Text.Json.JsonSerializer.SerializeToElement(new { type = "object" }),
            Annotations = new ToolAnnotations { ReadOnlyHint = true },
        };

        var extras = Enumerable.Range(0, 6).Select(i => new string((char)('a' + i), 100));
        var tools = CaseToolCatalog.Names.Append("get_policy").Concat(extras).Select(Listed).ToList();
        await using var server = await GateServer.StartAsync(builder => builder.WithListToolsHandler((_, _) => ValueTask.FromResult(new ListToolsResult { Tools = tools })));

        var ex = await Assert.ThrowsAsync<AgentToolException>(() => server.Toolbox().ConnectAsync(Ct));

        Assert.Equal("protocol_error", ex.ErrorKind);
        Assert.Contains("duplicated: get_policy;", ex.Message, StringComparison.Ordinal);
        Assert.Equal(McpAgentToolbox.MaxErrorLength, ex.Message.Length);
    }

    [Fact]
    public async Task A_tool_that_is_not_read_only_is_refused_before_the_tool_set_is_compared()
    {
        await using var server = await GateServer.StartAsync(tools => tools.WithTools<WriteAndExtraTools>());

        var ex = await Assert.ThrowsAsync<AgentToolException>(() => server.Toolbox().ConnectAsync(Ct));

        Assert.Equal("not_read_only", ex.ErrorKind);
        Assert.Contains("delete_case", ex.Message, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_long_write_tool_name_is_clipped_to_64_characters_in_the_not_read_only_message()
    {
        var name = new string('w', 100);
        var tool = McpServerTool.Create(() => "deleted", new McpServerToolCreateOptions { Name = name, ReadOnly = false, Destructive = true });
        await using var server = await GateServer.StartAsync(tools => tools.WithTools([tool]));

        var ex = await Assert.ThrowsAsync<AgentToolException>(() => server.Toolbox().ConnectAsync(Ct));

        Assert.Equal("not_read_only", ex.ErrorKind);
        Assert.Contains($"The tool {name[..64]} is not declared read-only.", ex.Message, StringComparison.Ordinal);
        Assert.DoesNotContain(name[..65], ex.Message, StringComparison.Ordinal);
        Assert.True(ex.Message.Length <= McpAgentToolbox.MaxErrorLength);
    }

    [McpServerToolType]
    private sealed class PolicyOnlyTools
    {
        [McpServerTool(Name = "get_policy", ReadOnly = true), Description("Only the policy.")]
        public static string GetPolicy() => "{}";
    }

    [McpServerToolType]
    private sealed class CatalogLookAlikeTools
    {
        [McpServerTool(Name = "get_extraction_status", ReadOnly = true), Description("Look-alike.")]
        public static string Status() => "{}";

        [McpServerTool(Name = "get_invoice", ReadOnly = true), Description("Look-alike.")]
        public static string Invoice() => "{}";

        [McpServerTool(Name = "get_validator_findings", ReadOnly = true), Description("Look-alike.")]
        public static string Findings() => "{}";

        [McpServerTool(Name = "get_policy", ReadOnly = true), Description("Look-alike.")]
        public static string Policy() => "{}";

        [McpServerTool(Name = "list_cases", ReadOnly = true), Description("Not in the catalog.")]
        public static string ListCases() => "{}";
    }

    [McpServerToolType]
    private sealed class WriteAndExtraTools
    {
        [McpServerTool(Name = "delete_case", ReadOnly = false, Destructive = true), Description("Deletes a case.")]
        public static string DeleteCase() => "deleted";

        [McpServerTool(Name = "list_cases", ReadOnly = true), Description("Not in the catalog.")]
        public static string ListCases() => "{}";
    }

    [McpServerToolType]
    private sealed class FaultTools
    {
        [McpServerTool(Name = "slow_tool", ReadOnly = true), Description("Never finishes on its own.")]
        public static async Task<string> Slow(CancellationToken cancellationToken)
        {
            await Task.Delay(Timeout.InfiniteTimeSpan, cancellationToken);
            return "never";
        }

        [McpServerTool(Name = "long_error", ReadOnly = true), Description("Fails with a very long message.")]
        public static string LongError() => throw new McpException(new string('x', 500));

        [McpServerTool(Name = "surrogate_error", ReadOnly = true), Description("Fails with text that ends in an astral character.")]
        public static string SurrogateError(int pad) => throw new McpException(new string('x', pad) + "\U0001F600");

        [McpServerTool(Name = "ascii_error", ReadOnly = true), Description("Fails with ASCII text of a given length.")]
        public static string AsciiError(int length) => throw new McpException(new string('x', length));
    }

    /// <summary>A host that accepts the request and never answers, so a connect cannot succeed however fast the machine is.</summary>
    private sealed class SilentHandler : HttpMessageHandler
    {
        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            await Task.Delay(Timeout.InfiniteTimeSpan, cancellationToken);
            return new HttpResponseMessage();
        }
    }

    /// <summary>A second in-process MCP server, read-only tools that misbehave.</summary>
    private sealed class FaultServer : IAsyncDisposable
    {
        private readonly WebApplication _app;
        private readonly HttpClient _http;

        private FaultServer(WebApplication app)
        {
            _app = app;
            _http = app.GetTestClient();
        }

        public static async Task<FaultServer> StartAsync()
        {
            var builder = WebApplication.CreateBuilder();
            builder.WebHost.UseTestServer();
            builder.Services.AddMcpServer()
                .WithHttpTransport(o => o.SessionMode = HttpServerSessionMode.Stateless)
                .WithTools<FaultTools>();
            var app = builder.Build();
            app.MapMcp("/mcp");
            await app.StartAsync();
            return new FaultServer(app);
        }

        // The expected set is this server's own tools, so the exact-set gate does not refuse the fault servers (Research Pitfall 1).
        public McpAgentToolbox Toolbox(TimeSpan callTimeout, TimeSpan? connectTimeout = null) =>
            new(new Uri("http://localhost/mcp"), _http, callTimeout, connectTimeout, ["slow_tool", "long_error", "surrogate_error", "ascii_error"]);

        public async ValueTask DisposeAsync()
        {
            _http.Dispose();
            await _app.StopAsync();
            await _app.DisposeAsync();
        }
    }

    /// <summary>An in-process MCP server serving whatever tools the caller registers, behind the default exact-set gate.</summary>
    private sealed class GateServer : IAsyncDisposable
    {
        private readonly WebApplication _app;
        private readonly HttpClient _http;

        private GateServer(WebApplication app)
        {
            _app = app;
            _http = app.GetTestClient();
        }

        public static async Task<GateServer> StartAsync(Func<IMcpServerBuilder, IMcpServerBuilder> registerTools)
        {
            var builder = WebApplication.CreateBuilder();
            builder.WebHost.UseTestServer();
            registerTools(builder.Services.AddMcpServer().WithHttpTransport(o => o.SessionMode = HttpServerSessionMode.Stateless));
            var app = builder.Build();
            app.MapMcp("/mcp");
            await app.StartAsync();
            return new GateServer(app);
        }

        public McpAgentToolbox Toolbox() => new(new Uri("http://localhost/mcp"), _http, GenerousTimeout);

        public async ValueTask DisposeAsync()
        {
            _http.Dispose();
            await _app.StopAsync();
            await _app.DisposeAsync();
        }
    }
}
