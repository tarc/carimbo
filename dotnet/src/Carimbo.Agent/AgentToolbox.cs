using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Carimbo.Decisions;
using Carimbo.Llm;
using ModelContextProtocol;
using ModelContextProtocol.Client;
using ModelContextProtocol.Protocol;

namespace Carimbo.Agent;

/// <summary>Opens a tool session per run. A session is never reused across runs: the Tools host is stateless.</summary>
public interface IAgentToolbox
{
    /// <exception cref="AgentToolException">The host is unreachable, answers badly or serves a tool that is not read-only.</exception>
    Task<IAgentToolSession> ConnectAsync(CancellationToken cancellationToken);
}

/// <summary>The tools of one run and the way to call them.</summary>
public interface IAgentToolSession : IAsyncDisposable
{
    /// <summary>The listed tools, in the order the host served them.</summary>
    IReadOnlyList<LlmToolDefinition> Tools { get; }

    /// <summary>Calls one tool. A tool that ran and reported an error is a result with <see cref="AgentToolResult.IsError"/>.</summary>
    /// <exception cref="AgentToolException">The call could not be made or did not complete.</exception>
    Task<AgentToolResult> CallAsync(string name, string argumentsJson, CancellationToken cancellationToken);
}

/// <summary>What a tool call returned. <see cref="ErrorKind"/> and <see cref="ErrorMessage"/> are set only for an error.</summary>
public sealed record AgentToolResult(bool IsError, string Content, string? ErrorKind, string? ErrorMessage);

/// <summary>
/// A tool call or listing that failed before it returned a result. <see cref="ErrorKind"/> is one of
/// <c>protocol_error</c>, <c>transport_error</c>, <c>timeout</c>, <c>not_read_only</c>, <c>invalid_arguments</c>
/// or <c>unknown_tool</c>. The message never carries a path, a key or a response body.
/// </summary>
public sealed class AgentToolException(string errorKind, string message) : Exception(message)
{
    public string ErrorKind { get; } = errorKind;
}

/// <summary>
/// The MCP client side of the Tools host (AGT-01, D-35): one <see cref="McpClient"/> per run over Streamable HTTP,
/// listing the tools into Carimbo records. It refuses a server that lists any tool whose ReadOnlyHint is not true,
/// so the agent can only ever call read-only tools (D-09, T-03.1-25). It also refuses a host whose tool set is not exactly
/// the expected one (by default <see cref="CaseToolCatalog.Names"/>, none missing and none extra), so a wrong or partial host
/// is a tool failure before the first paid call (D-04).
/// <c>connectTimeout</c> bounds <see cref="ConnectAsync"/> (the handshake and the tool listing) and <c>callTimeout</c> bounds
/// each tool call. When <c>connectTimeout</c> is left out it equals <c>callTimeout</c>, so a caller that sets only
/// <c>callTimeout</c> keeps one budget for both steps.
/// </summary>
public sealed class McpAgentToolbox(
    Uri endpoint,
    HttpClient? httpClient = null,
    TimeSpan? callTimeout = null,
    TimeSpan? connectTimeout = null,
    IReadOnlyCollection<string>? expectedTools = null) : IAgentToolbox
{
    /// <summary>The longest tool error text kept on a result, in characters.</summary>
    public const int MaxErrorLength = 300;

    /// <summary>
    /// The longest tool name copied into a protocol_error message or a tool failure record, in characters. One constant for
    /// the host-chosen names clipped here and the model-chosen names the runner clips (IN-05).
    /// </summary>
    internal const int MaxToolNameLength = 64;

    private static readonly string[] SchemaMembers = ["type", "properties", "required"];

    private static readonly TimeSpan DefaultTimeout = TimeSpan.FromSeconds(30);

    private readonly TimeSpan _callTimeout = callTimeout ?? DefaultTimeout;

    // Repeats callTimeout because a field initializer cannot read _callTimeout (CS0236).
    private readonly TimeSpan _connectTimeout = connectTimeout ?? callTimeout ?? DefaultTimeout;

    private readonly IReadOnlyCollection<string> _expectedTools = expectedTools ?? CaseToolCatalog.Names;

    public async Task<IAgentToolSession> ConnectAsync(CancellationToken cancellationToken)
    {
        using var linked = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        linked.CancelAfter(_connectTimeout);
        McpClient? client = null;
        try
        {
            var options = new HttpClientTransportOptions { Endpoint = endpoint, TransportMode = HttpTransportMode.StreamableHttp };
            var transport = httpClient is null
                ? new HttpClientTransport(options)
                : new HttpClientTransport(options, httpClient, ownsHttpClient: false);
            client = await McpClient.CreateAsync(transport, cancellationToken: linked.Token).ConfigureAwait(false);
            var listed = await client.ListToolsAsync(cancellationToken: linked.Token).ConfigureAwait(false);
            var definitions = new List<LlmToolDefinition>(listed.Count);
            foreach (var tool in listed)
            {
                if (tool.ProtocolTool.Annotations?.ReadOnlyHint != true)
                {
                    throw new AgentToolException(
                        "not_read_only",
                        Truncate($"The tool {NameList([tool.Name])} is not declared read-only."));
                }

                definitions.Add(new LlmToolDefinition(tool.Name, tool.Description ?? string.Empty, AdapterSchema(tool.JsonSchema)));
            }

            RequireExpectedToolSet(definitions);
            return new Session(client, definitions, _callTimeout);
        }
        catch (Exception ex)
        {
            if (client is not null)
            {
                await client.DisposeAsync().ConfigureAwait(false);
            }

            var mapped = Map(ex, cancellationToken, "listing the tools");
            if (mapped is null)
            {
                throw;
            }

            throw mapped;
        }
    }

    // Names only, each clipped, so nothing else the host says reaches the record (T-11-04). A name listed twice is refused too:
    // the set comparison alone would let it through and the first model call would then fail on the duplicate (WR-03).
    private void RequireExpectedToolSet(List<LlmToolDefinition> listed)
    {
        var served = listed.Select(t => t.Name).ToHashSet(StringComparer.Ordinal);
        var expected = _expectedTools.ToHashSet(StringComparer.Ordinal);
        var missing = expected.Where(name => !served.Contains(name)).Order(StringComparer.Ordinal).ToList();
        var unexpected = served.Where(name => !expected.Contains(name)).Order(StringComparer.Ordinal).ToList();
        var duplicated = listed.GroupBy(t => t.Name, StringComparer.Ordinal)
            .Where(group => group.Count() > 1)
            .Select(group => group.Key)
            .Order(StringComparer.Ordinal)
            .ToList();
        if (missing.Count == 0 && unexpected.Count == 0 && duplicated.Count == 0)
        {
            return;
        }

        // The duplicated part comes before the unexpected one: missing names come from the catalog and stay short, while a host
        // can serve many long unexpected names, and the 300-character cut must not drop the fact that is easiest to lose (IN-04).
        var middle = duplicated.Count == 0 ? string.Empty : $"; duplicated: {NameList(duplicated)}";
        throw new AgentToolException(
            "protocol_error",
            Truncate($"The Tools host served a tool set other than the expected one; missing: {NameList(missing)}{middle}; unexpected: {NameList(unexpected)}."));
    }

    private static string NameList(List<string> names) =>
        names.Count == 0 ? "none" : string.Join(", ", names.Select(name => ClipSafe(name, MaxToolNameLength)));

    private static string Truncate(string text) => ClipSafe(text, MaxErrorLength);

    /// <summary>
    /// Cuts <paramref name="text"/> to at most <paramref name="max"/> characters and never ends on a lone high surrogate:
    /// System.Text.Json refuses one when the response is written (IN-02, WR-01, T-11-05).
    /// </summary>
    internal static string ClipSafe(string text, int max) =>
        text.Length <= max
            ? text
            : text[..(char.IsHighSurrogate(text[max - 1]) ? max - 1 : max)];

    /// <summary>
    /// Maps what an MCP call can throw to an <see cref="AgentToolException"/> with a fixed message (kinds, never
    /// bodies or paths). A cancellation requested by the caller maps to null, so it propagates.
    /// </summary>
    internal static AgentToolException? Map(Exception exception, CancellationToken caller, string action) => exception switch
    {
        AgentToolException known => known,
        OperationCanceledException when caller.IsCancellationRequested => null,
        OperationCanceledException => new AgentToolException("timeout", $"The Tools host did not finish {action} in time."),
        McpException => new AgentToolException("protocol_error", $"The Tools host answered with a protocol error while {action}."),
        HttpRequestException or IOException => new AgentToolException("transport_error", $"The Tools host could not be reached while {action}."),
        // A malformed JSON-RPC body or a session the client already closed: the host did not answer usably, which D-35 treats
        // like any other tool failure. ObjectDisposedException is an InvalidOperationException.
        JsonException or InvalidOperationException => new AgentToolException("protocol_error", $"The Tools host answered unusably while {action}."),
        _ => null,
    };

    // The Anthropic adapter models only type, properties and required in a tool input schema and refuses anything
    // else, so the definition carries exactly those three members of the listed schema.
    private static string AdapterSchema(JsonElement listed)
    {
        var schema = new JsonObject();
        foreach (var member in SchemaMembers)
        {
            if (listed.TryGetProperty(member, out var value))
            {
                schema[member] = JsonNode.Parse(value.GetRawText());
            }
        }

        return schema.ToJsonString();
    }

    private sealed class Session(McpClient client, IReadOnlyList<LlmToolDefinition> tools, TimeSpan callTimeout) : IAgentToolSession
    {
        public IReadOnlyList<LlmToolDefinition> Tools { get; } = tools;

        public async Task<AgentToolResult> CallAsync(string name, string argumentsJson, CancellationToken cancellationToken)
        {
            var arguments = ParseArguments(argumentsJson);
            using var linked = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
            linked.CancelAfter(callTimeout);
            CallToolResult result;
            try
            {
                result = await client.CallToolAsync(name, arguments, cancellationToken: linked.Token).ConfigureAwait(false);
            }
            catch (Exception ex) when (Map(ex, cancellationToken, "calling a tool") is { } mapped)
            {
                throw mapped;
            }

            var text = new StringBuilder();
            foreach (var block in result.Content.OfType<TextContentBlock>())
            {
                text.Append(block.Text);
            }

            return result.IsError == true
                ? new AgentToolResult(true, string.Empty, "is_error", Truncate(text.ToString()))
                : new AgentToolResult(false, text.ToString(), null, null);
        }

        public ValueTask DisposeAsync() => client.DisposeAsync();

        private static Dictionary<string, object?> ParseArguments(string argumentsJson)
        {
            try
            {
                using var document = JsonDocument.Parse(argumentsJson);
                if (document.RootElement.ValueKind != JsonValueKind.Object)
                {
                    throw new AgentToolException("invalid_arguments", "The tool arguments are not a JSON object.");
                }

                var arguments = new Dictionary<string, object?>(StringComparer.Ordinal);
                foreach (var property in document.RootElement.EnumerateObject())
                {
                    arguments[property.Name] = property.Value.Clone();
                }

                return arguments;
            }
            catch (JsonException)
            {
                throw new AgentToolException("invalid_arguments", "The tool arguments are not valid JSON.");
            }
        }

    }
}
