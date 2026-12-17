using Carimbo.Llm;

namespace Carimbo.Agent.Tests;

/// <summary>
/// A scripted provider double: it answers by step (the number of follow-up turns divided by two), counts calls and
/// keeps every request it saw.
/// </summary>
internal sealed class ScriptedGateway(Func<int, LlmRequest, LlmResponse> respond) : ILlmGateway
{
    private int _calls;

    public int Calls => Volatile.Read(ref _calls);

    public List<LlmRequest> Requests { get; } = [];

    public Task<LlmResponse> CompleteAsync(LlmRequest request, CancellationToken cancellationToken)
    {
        Interlocked.Increment(ref _calls);
        lock (Requests)
        {
            Requests.Add(request);
        }

        return Task.FromResult(respond(request.FollowUps.Count / 2, request));
    }
}

/// <summary>Wraps a toolbox and records every call that reaches a session, so a test can see what was never sent.</summary>
internal sealed class RecordingToolbox(IAgentToolbox inner) : IAgentToolbox
{
    public List<(string Name, string ArgumentsJson)> Calls { get; } = [];

    public int Connects { get; private set; }

    public async Task<IAgentToolSession> ConnectAsync(CancellationToken cancellationToken)
    {
        Connects++;
        return new RecordingSession(await inner.ConnectAsync(cancellationToken), Calls);
    }

    private sealed class RecordingSession(IAgentToolSession inner, List<(string Name, string ArgumentsJson)> calls) : IAgentToolSession
    {
        public IReadOnlyList<LlmToolDefinition> Tools => inner.Tools;

        public Task<AgentToolResult> CallAsync(string name, string argumentsJson, CancellationToken cancellationToken)
        {
            lock (calls)
            {
                calls.Add((name, argumentsJson));
            }

            return inner.CallAsync(name, argumentsJson, cancellationToken);
        }

        public ValueTask DisposeAsync() => inner.DisposeAsync();
    }
}

/// <summary>A toolbox with the four catalog tools whose calls are answered by a function, for faults the real host cannot make.</summary>
internal sealed class FakeToolbox(Func<string, string, CancellationToken, Task<AgentToolResult>> call) : IAgentToolbox
{
    public static IReadOnlyList<LlmToolDefinition> Definitions { get; } =
    [
        new(Decisions.CaseToolCatalog.GetExtractionStatus, Decisions.CaseToolCatalog.GetExtractionStatusDescription, CaseSchema),
        new(Decisions.CaseToolCatalog.GetInvoice, Decisions.CaseToolCatalog.GetInvoiceDescription, CaseSchema),
        new(Decisions.CaseToolCatalog.GetValidatorFindings, Decisions.CaseToolCatalog.GetValidatorFindingsDescription, CaseSchema),
        new(Decisions.CaseToolCatalog.GetPolicy, Decisions.CaseToolCatalog.GetPolicyDescription, "{\"type\":\"object\",\"properties\":{}}"),
    ];

    private const string CaseSchema =
        "{\"type\":\"object\",\"properties\":{\"case_id\":{\"type\":\"string\"}},\"required\":[\"case_id\"]}";

    public Task<IAgentToolSession> ConnectAsync(CancellationToken cancellationToken) =>
        Task.FromResult<IAgentToolSession>(new Session(call));

    private sealed class Session(Func<string, string, CancellationToken, Task<AgentToolResult>> call) : IAgentToolSession
    {
        public IReadOnlyList<LlmToolDefinition> Tools => Definitions;

        public Task<AgentToolResult> CallAsync(string name, string argumentsJson, CancellationToken cancellationToken) =>
            call(name, argumentsJson, cancellationToken);

        public ValueTask DisposeAsync() => ValueTask.CompletedTask;
    }
}
