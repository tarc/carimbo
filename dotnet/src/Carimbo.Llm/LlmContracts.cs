namespace Carimbo.Llm;

/// <summary>
/// The single seam between the pipeline and a model provider. Provider types never cross it:
/// callers see only the Carimbo-owned records below.
/// </summary>
public interface ILlmGateway
{
    Task<LlmResponse> CompleteAsync(LlmRequest request, CancellationToken cancellationToken);
}

/// <summary>A document attached to a request, for example a DANFE PDF.</summary>
public sealed record LlmDocument(string MediaType, ReadOnlyMemory<byte> Content);

public enum LlmTurnRole
{
    Assistant,
    User,
}

/// <summary>What one <see cref="LlmContentBlock"/> of a model answer is.</summary>
public enum LlmContentKind
{
    Text,
    ToolUse,
    Thinking,
    RedactedThinking,
}

/// <summary>A tool call the model asked for. <see cref="InputJson"/> is the tool input object as compact JSON text.</summary>
public sealed record LlmToolCall(string Id, string Name, string InputJson);

/// <summary>
/// One block of a model answer, in the order the model produced it. Thinking signatures must be echoed
/// unchanged on the next request, so they are carried as received.
/// </summary>
public sealed record LlmContentBlock(LlmContentKind Kind)
{
    /// <summary>The text of a <see cref="LlmContentKind.Text"/> or <see cref="LlmContentKind.Thinking"/> block.</summary>
    public string? Text { get; init; }

    /// <summary>The signature of a <see cref="LlmContentKind.Thinking"/> block.</summary>
    public string? Signature { get; init; }

    /// <summary>The opaque payload of a <see cref="LlmContentKind.RedactedThinking"/> block.</summary>
    public string? Data { get; init; }

    /// <summary>The call of a <see cref="LlmContentKind.ToolUse"/> block.</summary>
    public LlmToolCall? ToolCall { get; init; }

    public static LlmContentBlock OfText(string text) => new(LlmContentKind.Text) { Text = text };

    public static LlmContentBlock OfToolUse(LlmToolCall call) => new(LlmContentKind.ToolUse) { ToolCall = call };

    public static LlmContentBlock OfThinking(string text, string signature) =>
        new(LlmContentKind.Thinking) { Text = text, Signature = signature };

    public static LlmContentBlock OfRedactedThinking(string data) =>
        new(LlmContentKind.RedactedThinking) { Data = data };
}

/// <summary>The result of one tool call, sent back to the model on the next user turn.</summary>
public sealed record LlmToolResult(string ToolUseId, string Content, bool IsError);

/// <summary>A tool the model may call. <see cref="InputSchemaJson"/> is the exact JSON Schema string to send.</summary>
public sealed record LlmToolDefinition(string Name, string Description, string InputSchemaJson);

/// <summary>One follow-up turn of a conversation, for example a previous model answer or a repair instruction.</summary>
public sealed record LlmTurn(LlmTurnRole Role, string Text)
{
    /// <summary>
    /// Assistant turn only: the model's content blocks to echo unchanged and in order. When non-empty, Text is
    /// not sent.
    /// </summary>
    public IReadOnlyList<LlmContentBlock> Blocks { get; init; } = [];

    /// <summary>
    /// User turn only: one result per tool_use of the preceding assistant turn, in the same order. Text is sent
    /// after them only when non-empty.
    /// </summary>
    public IReadOnlyList<LlmToolResult> ToolResults { get; init; } = [];
}

/// <param name="Model">Requested model identifier, sent as given.</param>
/// <param name="MaxTokens">Output token cap, including any thinking tokens.</param>
/// <param name="Prompt">Instruction text.</param>
/// <param name="Document">The attached document; null for a request without one, such as an agent step.</param>
/// <param name="OutputSchemaJson">The output JSON Schema as the exact string to send, so the bytes are known.</param>
public sealed record LlmRequest(
    string Model,
    int MaxTokens,
    string Prompt,
    LlmDocument? Document,
    string OutputSchemaJson)
{
    /// <summary>The system prompt, when the request has one. Part of the response-cache key.</summary>
    public string? SystemPrompt { get; init; }

    /// <summary>The tools the model may call, in order. Part of the response-cache key.</summary>
    public IReadOnlyList<LlmToolDefinition> Tools { get; init; } = [];

    /// <summary>
    /// Turns after the first user message (document and prompt): alternating assistant then user, and ending on
    /// a user turn. A conversation that ends on an assistant turn is prefill, which current models reject.
    /// </summary>
    public IReadOnlyList<LlmTurn> FollowUps { get; init; } = [];

    /// <summary>Sets a prompt-cache breakpoint on the document block so follow-up turns can reuse it.</summary>
    public bool CacheDocument { get; init; }

    /// <summary>
    /// Version label of the extraction prompt that produced <see cref="Prompt"/>. Part of the response-cache key
    /// (LLM-04, EXT-05); the provider never sees it.
    /// </summary>
    public string? PromptVersion { get; init; }

    /// <summary>
    /// Version label of the repair prompt used for follow-up turns. Part of the response-cache key; the provider
    /// never sees it.
    /// </summary>
    public string? RepairPromptVersion { get; init; }

    /// <summary>
    /// Distinguishes deliberate replicates of an otherwise identical request, so two replicates do not share one
    /// cached answer. Part of the response-cache key; the provider never sees it.
    /// </summary>
    public string? ReplicateSalt { get; init; }

    /// <summary>
    /// How the response cache treats this call; null means the host default. Never part of the cache key, so the
    /// same request maps to the same entry in every mode.
    /// </summary>
    public LlmCacheMode? CacheMode { get; init; }

    /// <summary>
    /// The reasoning effort, sent as <c>output_config.effort</c> only when set. Part of the response-cache key, so
    /// a replay never serves an answer recorded at another effort (D-07).
    /// </summary>
    public LlmEffort? Effort { get; init; }
}

/// <summary>The effort levels the provider accepts. Wire names: low, medium, high, xhigh, max.</summary>
public enum LlmEffort
{
    Low,
    Medium,
    High,
    XHigh,
    Max,
}

/// <summary>The exact wire names of <see cref="LlmEffort"/>: ordinal match only, any other spelling fails.</summary>
public static class LlmEfforts
{
    public static bool TryParse(string? value, out LlmEffort effort)
    {
        switch (value)
        {
            case "low":
                effort = LlmEffort.Low;
                return true;
            case "medium":
                effort = LlmEffort.Medium;
                return true;
            case "high":
                effort = LlmEffort.High;
                return true;
            case "xhigh":
                effort = LlmEffort.XHigh;
                return true;
            case "max":
                effort = LlmEffort.Max;
                return true;
            default:
                effort = default;
                return false;
        }
    }

    public static string ToWire(LlmEffort effort) => effort switch
    {
        LlmEffort.Low => "low",
        LlmEffort.Medium => "medium",
        LlmEffort.High => "high",
        LlmEffort.XHigh => "xhigh",
        LlmEffort.Max => "max",
        _ => throw new ArgumentOutOfRangeException(nameof(effort), effort, "Unknown effort."),
    };
}

/// <summary>How the response cache treats a call (D-19). Wire names: off, read_write, read_only, refresh.</summary>
public enum LlmCacheMode
{
    /// <summary>Bypass the cache: always call the provider, never write.</summary>
    Off,

    /// <summary>
    /// Serve a stored end_turn or tool_use answer when there is one; otherwise (no entry, or a stored refusal or
    /// truncation) call the provider and store an end_turn, tool_use, refusal or max_tokens answer over it (D-54).
    /// </summary>
    ReadWrite,

    /// <summary>
    /// Serve any stored answer, a refusal or truncation included, or fail with <see cref="LlmFailureKind.CacheMiss"/>;
    /// never call the provider (D-54).
    /// </summary>
    ReadOnly,

    /// <summary>
    /// Ignore any stored answer, call the provider and overwrite the entry with an end_turn, tool_use, refusal or
    /// max_tokens answer, except that a refusal or truncation never replaces a stored end_turn or tool_use entry (D-54).
    /// </summary>
    Refresh,
}

/// <summary>What the cache did for one call.</summary>
public enum LlmCacheStatus
{
    Hit,
    Miss,
    Refresh,
}

/// <summary>The cache layer's report on one call; <see cref="Stored"/> is true when this call wrote an entry.</summary>
public sealed record LlmCacheInfo(LlmCacheMode Mode, LlmCacheStatus Status, string Key, bool Stored);

/// <summary>
/// Where the response cache lives and which mode applies when a request names none. <paramref name="Locked"/> means the
/// host serves only <paramref name="DefaultMode"/>; a request may not choose another mode.
/// </summary>
public sealed record LlmCacheSettings(string Directory, LlmCacheMode DefaultMode, bool Locked = false);

/// <summary>The exact wire names of <see cref="LlmCacheMode"/>: ordinal match only, any other spelling fails.</summary>
public static class LlmCacheModes
{
    public static bool TryParse(string? value, out LlmCacheMode mode)
    {
        switch (value)
        {
            case "off":
                mode = LlmCacheMode.Off;
                return true;
            case "read_write":
                mode = LlmCacheMode.ReadWrite;
                return true;
            case "read_only":
                mode = LlmCacheMode.ReadOnly;
                return true;
            case "refresh":
                mode = LlmCacheMode.Refresh;
                return true;
            default:
                mode = default;
                return false;
        }
    }

    public static string ToWire(LlmCacheMode mode) => mode switch
    {
        LlmCacheMode.Off => "off",
        LlmCacheMode.ReadWrite => "read_write",
        LlmCacheMode.ReadOnly => "read_only",
        LlmCacheMode.Refresh => "refresh",
        _ => throw new ArgumentOutOfRangeException(nameof(mode), mode, "Unknown cache mode."),
    };
}

public enum LlmStopReason
{
    EndTurn,
    MaxTokens,
    Refusal,
    StopSequence,
    Other,

    /// <summary>The model asked for tool calls; see <see cref="LlmResponse.ToolCalls"/>.</summary>
    ToolUse,
}

/// <summary>Token counts per billing class. <see cref="InputTokens"/> is the uncached remainder only.</summary>
public sealed record LlmUsage(
    long InputTokens,
    long OutputTokens,
    long CacheReadTokens,
    long CacheWrite5mTokens,
    long CacheWrite1hTokens)
{
    public static LlmUsage Zero { get; } = new(0, 0, 0, 0, 0);
}

/// <summary>Cost of one call. A null amount means the cost could not be priced; see <see cref="Warning"/>.</summary>
public sealed record LlmCost(decimal? AmountUsd, string PricingVersion, string? Warning);

public sealed record LlmResponse(
    string Text,
    LlmStopReason StopReason,
    string? StopDetail,
    LlmUsage Usage,
    string ModelRequested,
    string? ModelReturned,
    string? ProviderMessageId,
    TimeSpan Latency,
    int HttpAttempts)
{
    /// <summary>The model's content blocks in the order it produced them. Text is the concatenation of the text blocks.</summary>
    public IReadOnlyList<LlmContentBlock> Blocks { get; init; } = [];

    /// <summary>The tool calls of <see cref="Blocks"/>, in order.</summary>
    public IReadOnlyList<LlmToolCall> ToolCalls =>
        [.. Blocks.Where(b => b is { Kind: LlmContentKind.ToolUse, ToolCall: not null }).Select(b => b.ToolCall!)];

    /// <summary>Set by the cost-accounting layer; absent until then.</summary>
    public LlmCost? Cost { get; init; }

    /// <summary>Set by the cache layer; null when no cache was consulted.</summary>
    public LlmCacheInfo? Cache { get; init; }
}

public enum LlmFailureKind
{
    NotConfigured,
    Auth,
    BadRequest,
    RateLimit,
    Overloaded,
    ServerError,
    Timeout,
    Network,

    /// <summary>A read_only call found no cache entry and made no provider call.</summary>
    CacheMiss,
}

/// <summary>How one HTTP attempt of a call ended, as far as the handler could tell (D-01).</summary>
public enum LlmHttpAttemptEnd
{
    /// <summary>The provider answered and the response reached the handler; <see cref="LlmHttpAttempt.Status"/> holds its status.</summary>
    Responded,

    /// <summary>The attempt failed while the connection was being established, before any request byte was written.</summary>
    NotSent,

    /// <summary>The attempt ended in some other way (a timeout, a reset, a response that ended early): the provider may have received and billed it.</summary>
    MaybeSent,
}

/// <summary>
/// One HTTP attempt of a call. <see cref="ProvablyUnbilled"/> is true only when the provider cannot have billed it:
/// the request was never sent, or the answer was a 4xx other than 408 and 499. No status of 500 or above qualifies:
/// the provider's documentation is silent on billing 5xx and 529 (D-02).
/// </summary>
public readonly record struct LlmHttpAttempt(LlmHttpAttemptEnd End, int? Status)
{
    public bool ProvablyUnbilled =>
        End == LlmHttpAttemptEnd.NotSent
        || (End == LlmHttpAttemptEnd.Responded && Status is >= 400 and <= 499 and not 408 and not 499);
}

/// <summary>
/// A provider call that did not produce a response, classified without provider types. <see cref="HttpStatus"/> is the
/// status of the last HTTP attempt only; <see cref="HttpAttempts"/> says how many attempts the call made (the SDK
/// retries inside one call), so a caller can tell a single rejected request from a failure that follows earlier attempts
/// that may have been billed (WR-06). <see cref="AttemptEvidence"/> records how every attempt ended, and
/// <see cref="ProvablyUnbilled"/> is true only when the evidence holds at least one attempt and every attempt is provably
/// unbilled. An exception built without evidence keeps the older rule, <see cref="ProvablyUnbilledByStatus"/>. The
/// evidence stays inside the process: it is not part of any wire contract.
/// </summary>
public sealed class LlmGatewayException(
    LlmFailureKind kind,
    string message,
    int? httpStatus = null,
    string? requestId = null,
    Exception? innerException = null,
    int httpAttempts = 1,
    IReadOnlyList<LlmHttpAttempt>? attemptEvidence = null) : Exception(message, innerException)
{
    private readonly IReadOnlyList<LlmHttpAttempt>? evidence = attemptEvidence;

    public LlmFailureKind Kind { get; } = kind;

    public int? HttpStatus { get; } = httpStatus;

    /// <summary>The HTTP attempts the call made, retries included. A source that makes no retries leaves the default of 1.</summary>
    public int HttpAttempts { get; } = httpAttempts;

    public string? RequestId { get; } = requestId;

    /// <summary>How each HTTP attempt of the call ended, in order; empty when the source recorded none.</summary>
    public IReadOnlyList<LlmHttpAttempt> AttemptEvidence => evidence ?? [];

    /// <summary>
    /// True only when the provider cannot have billed the call. With evidence: at least one attempt and every attempt
    /// provably unbilled (an empty list is never proof). Without evidence: <see cref="ProvablyUnbilledByStatus"/>.
    /// </summary>
    public bool ProvablyUnbilled => evidence is null
        ? ProvablyUnbilledByStatus(HttpStatus, HttpAttempts)
        : evidence.Count > 0 && evidence.All(a => a.ProvablyUnbilled);

    /// <summary>The rule for a failure with no per-attempt evidence: one attempt, answered with a 4xx other than 408 and 499.</summary>
    public static bool ProvablyUnbilledByStatus(int? httpStatus, int httpAttempts) =>
        httpAttempts == 1 && httpStatus is >= 400 and <= 499 and not 408 and not 499;
}
