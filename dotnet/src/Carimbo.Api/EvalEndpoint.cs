using System.Diagnostics;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.Json.Serialization;
using Carimbo.Domain;
using Carimbo.Extraction;
using Carimbo.Extraction.Barcode;
using Carimbo.Llm;
using Carimbo.Validation;
using Microsoft.AspNetCore.Http.Features;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Options;
using HttpJsonOptions = Microsoft.AspNetCore.Http.Json.JsonOptions;

namespace Carimbo.Api;

/// <summary>
/// The eval endpoint: availability policy, static-key authentication, request validation and
/// response mapping. The route exists only where <see cref="TryMap"/> says so; elsewhere it is a 404.
/// </summary>
internal static class EvalEndpoint
{
    internal const string Route = "/eval/extractions";
    internal const string KeyConfig = "CARIMBO_EVAL_API_KEY";
    internal const long MaxBodyBytes = 10 * 1024 * 1024;

    private const string ApiKeyHeader = "X-Api-Key";
    private const string ContractVersion = "4";
    private const string PdfMediaType = "application/pdf";

    /// <summary>
    /// Maps <c>POST /eval/extractions</c> only in Development or Eval, with a configured
    /// <c>CARIMBO_EVAL_API_KEY</c> and a registered <see cref="ILlmGateway"/>. Logs one line naming
    /// each unmet condition (never a value).
    /// </summary>
    /// <returns><see langword="true"/> when the route was mapped.</returns>
    public static bool TryMap(WebApplication app, ILogger logger)
    {
        var evalKey = app.Configuration[KeyConfig];
        var environmentAllowed = app.Environment.IsDevelopment() || app.Environment.IsEnvironment("Eval");
        var keyConfigured = !string.IsNullOrEmpty(evalKey);
        var gatewayRegistered = app.Services.GetService<ILlmGateway>() is not null;

        if (!(environmentAllowed && keyConfigured && gatewayRegistered))
        {
            var unmet = new List<string>();
            if (!environmentAllowed)
            {
                unmet.Add("environment is not Development or Eval");
            }

            if (!keyConfigured)
            {
                unmet.Add($"{KeyConfig} is not set");
            }

            if (!gatewayRegistered)
            {
                unmet.Add("no ILlmGateway is registered");
            }

            logger.LogInformation("Eval endpoint {Route} is disabled: {Reasons}.", Route, string.Join("; ", unmet));
            return false;
        }

        // Only the hash of the key is kept, and nothing about a request is remembered between calls.
        var expectedKeyHash = SHA256.HashData(Encoding.UTF8.GetBytes(evalKey!));
        Func<HttpContext, Task<IResult>> handler = context => HandleAsync(context, expectedKeyHash);
        app.MapPost(Route, handler).WithMetadata(new RequestSizeLimitAttribute(MaxBodyBytes));
        logger.LogInformation("Eval endpoint {Route} is enabled.", Route);
        return true;
    }

    private static async Task<IResult> HandleAsync(HttpContext context, byte[] expectedKeyHash)
    {
        // Authenticate before touching the body, so an unauthenticated caller learns nothing.
        if (!IsAuthenticated(context, expectedKeyHash))
        {
            return Results.StatusCode(StatusCodes.Status401Unauthorized);
        }

        var (request, rejected) = await ReadBodyAsync<EvalRequest>(context, MaxBodyBytes);
        if (request is null)
        {
            return rejected!;
        }

        if (request.ContractVersion != ContractVersion)
        {
            return Invalid("contract_version", $"must be \"{ContractVersion}\".");
        }

        if (request.Document.MediaType != PdfMediaType)
        {
            return Invalid("document.media_type", $"must be \"{PdfMediaType}\".");
        }

        // Strict form only (T-02-23): a looser parse would let two spellings of one date reach the validator.
        DateOnly referenceDate;
        if (request.ReferenceDate is { } suppliedDate)
        {
            if (suppliedDate.ValueKind != JsonValueKind.String
                || !DateOnly.TryParseExact(
                    suppliedDate.GetString(),
                    "yyyy-MM-dd",
                    CultureInfo.InvariantCulture,
                    DateTimeStyles.None,
                    out referenceDate))
            {
                return Invalid("reference_date", "must be a date in YYYY-MM-DD form.");
            }
        }
        else
        {
            referenceDate = DateOnly.FromDateTime(
                context.RequestServices.GetRequiredService<TimeProvider>().GetUtcNow().UtcDateTime);
        }

        // Overrides stay raw JSON values until here, so a wrongly typed value is reported against its own field
        // and never echoed (T-03-10).
        var cacheSettings = context.RequestServices.GetService<LlmCacheSettings>();
        if (CheckCacheMode(request.Overrides?.CacheMode, cacheSettings, out var cacheMode) is { } badCacheMode)
        {
            return badCacheMode;
        }

        if (CheckReplicateSalt(request.Overrides?.ReplicateSalt, out var replicateSalt) is { } badSalt)
        {
            return badSalt;
        }

        // Only a catalogued, pinned prompt version can be chosen (EXT-05, D-30): no prompt text crosses this
        // boundary. The message lists the catalog and never the submitted value (T-03-10).
        string? promptVersion = null;
        if (request.Overrides?.PromptVersion is { } suppliedVersion)
        {
            if (suppliedVersion.ValueKind != JsonValueKind.String
                || suppliedVersion.GetString() is not { } versionName
                || !PromptCatalog.TryGet(versionName, out _))
            {
                return Invalid(
                    "overrides.prompt_version",
                    "must be one of " + string.Join(", ", PromptCatalog.Versions) + ".");
            }

            promptVersion = versionName;
        }

        var pricing = context.RequestServices.GetRequiredService<LlmPricingTable>();
        if (CheckModel(request.Overrides?.Model, pricing, out var model) is { } badModel)
        {
            return badModel;
        }

        // A JSON integer literal only: TryGetInt32 refuses 2.5, 2.0, 1E0 and out-of-range numbers, and a string,
        // boolean, array or object is refused by kind.
        int? maxRepairs = null;
        if (request.Overrides?.MaxRepairs is { } suppliedBudget)
        {
            if (suppliedBudget.ValueKind != JsonValueKind.Number
                || !suppliedBudget.TryGetInt32(out var budget)
                || budget is < 0 or > ExtractionSettings.MaxRepairsLimit)
            {
                return Invalid(
                    "overrides.max_repairs",
                    $"must be an integer from 0 to {ExtractionSettings.MaxRepairsLimit}.");
            }

            maxRepairs = budget;
        }

        // Allow-list of the five wire names, ordinal. Absent and JSON null both mean no effort, like max_repairs;
        // the message lists the levels and never the submitted value (T-06-01).
        LlmEffort? effort = null;
        if (request.Overrides?.Effort is { ValueKind: not JsonValueKind.Null } suppliedEffort)
        {
            if (suppliedEffort.ValueKind != JsonValueKind.String
                || !LlmEfforts.TryParse(suppliedEffort.GetString(), out var parsedEffort))
            {
                return Invalid("overrides.effort", "must be one of low, medium, high, xhigh, max.");
            }

            effort = parsedEffort;
        }

        // A JSON integer literal within the provider's limit, like max_repairs; absent and JSON null mean the host's
        // Extraction:MaxTokens. The message is fixed text and never the submitted value (D-59, T-06-56).
        int? maxTokens = null;
        if (request.Overrides?.MaxTokens is { ValueKind: not JsonValueKind.Null } suppliedCap)
        {
            if (suppliedCap.ValueKind != JsonValueKind.Number
                || !suppliedCap.TryGetInt32(out var cap)
                || cap is < 1 or > ExtractionSettings.MaxTokensLimit)
            {
                return Invalid(
                    "overrides.max_tokens",
                    $"must be an integer from 1 to {ExtractionSettings.MaxTokensLimit}.");
            }

            maxTokens = cap;
        }

        // The pipeline switch (D-64): JSON true or false only, absent and JSON null leave the host's setting. The message
        // is fixed text and never the submitted value (T-07-08).
        bool? accessKeyBarcode = null;
        if (request.Overrides?.AccessKeyBarcode is { ValueKind: not JsonValueKind.Null } suppliedSwitch)
        {
            if (suppliedSwitch.ValueKind is not (JsonValueKind.True or JsonValueKind.False))
            {
                return Invalid("overrides.access_key_barcode", "must be true or false.");
            }

            accessKeyBarcode = suppliedSwitch.GetBoolean();
        }

        var buffer = new byte[(request.Document.ContentBase64.Length * 3 / 4) + 3];
        if (!Convert.TryFromBase64String(request.Document.ContentBase64, buffer, out var written))
        {
            return Invalid("document.content_base64", "is not valid base64.");
        }

        var pdf = new ReadOnlyMemory<byte>(buffer, 0, written);
        if (!pdf.Span.StartsWith("%PDF-"u8))
        {
            return Invalid("document.content_base64", "does not decode to a PDF (missing %PDF- header).");
        }

        var ownedActivity = StartOwnedActivity(context, "Carimbo.Eval");

        try
        {
            var traceId = (Activity.Current?.TraceId ?? default).ToString();
            var extractor = context.RequestServices.GetRequiredService<IInvoiceExtractor>();
            var stopwatch = Stopwatch.StartNew();
            var extractionContext = new ExtractionContext(referenceDate)
            {
                Overrides = new ExtractionOverrides
                {
                    CacheMode = cacheMode,
                    ReplicateSalt = replicateSalt,
                    PromptVersion = promptVersion,
                    Model = model,
                    MaxRepairs = maxRepairs,
                    Effort = effort,
                    MaxTokens = maxTokens,
                    AccessKeyBarcode = accessKeyBarcode,
                },
            };
            var result = await extractor.ExtractAsync(pdf, extractionContext, context.RequestAborted);
            stopwatch.Stop();
            var pricingVersion = pricing.Version;
            var effectiveCacheMode = cacheMode ?? cacheSettings?.DefaultMode ?? LlmCacheMode.Off;
            return Results.Ok(EvalResponse.From(
                ContractVersion,
                request.CaseId,
                traceId,
                result,
                stopwatch.ElapsedMilliseconds,
                pricingVersion,
                LlmCacheModes.ToWire(effectiveCacheMode),
                replicateSalt));
        }
        finally
        {
            ownedActivity?.Stop();
        }
    }

    /// <summary>Ordinal ASCII allow-list; a regex <c>$</c> would also accept a trailing newline.</summary>
    internal static bool IsValidSalt(string? salt) =>
        salt is { Length: >= 1 and <= 64 }
        && salt.All(c => c is (>= 'A' and <= 'Z') or (>= 'a' and <= 'z') or (>= '0' and <= '9') or '.' or '_' or '-');

    /// <summary>A 400 naming the offending field, never echoing the payload.</summary>
    internal static IResult Invalid(string field, string problem) =>
        Results.ValidationProblem(new Dictionary<string, string[]> { [field] = [problem] });

    /// <summary>SHA-256 plus a fixed-time comparison of the <c>X-Api-Key</c> header against the configured key's hash.</summary>
    internal static bool IsAuthenticated(HttpContext context, byte[] expectedKeyHash)
    {
        var provided = context.Request.Headers[ApiKeyHeader].ToString();
        var providedHash = SHA256.HashData(Encoding.UTF8.GetBytes(provided));
        return provided.Length != 0 && CryptographicOperations.FixedTimeEquals(providedHash, expectedKeyHash);
    }

    /// <summary>
    /// Reads and strictly binds a JSON body: 415 for another media type, 413 above <paramref name="maxBytes"/>, a 400
    /// keyed by <c>body</c> for malformed, unknown or missing members. Exactly one of the two results is set.
    /// </summary>
    internal static async Task<(T? Body, IResult? Rejected)> ReadBodyAsync<T>(HttpContext context, long maxBytes)
        where T : class
    {
        if (!context.Request.HasJsonContentType())
        {
            return (null, Results.StatusCode(StatusCodes.Status415UnsupportedMediaType));
        }

        // TestServer does not enforce the server body limit, and a client can lie or omit the header,
        // so the declared length is checked here and the server limit is set as well.
        if (context.Request.ContentLength > maxBytes)
        {
            return (null, Results.StatusCode(StatusCodes.Status413PayloadTooLarge));
        }

        var bodyLimit = context.Features.Get<IHttpMaxRequestBodySizeFeature>();
        if (bodyLimit is { IsReadOnly: false })
        {
            bodyLimit.MaxRequestBodySize = maxBytes;
        }

        var jsonOptions = context.RequestServices.GetRequiredService<IOptions<HttpJsonOptions>>().Value.SerializerOptions;
        T? body;
        try
        {
            body = await context.Request.ReadFromJsonAsync<T>(jsonOptions, context.RequestAborted);
        }
        catch (JsonException)
        {
            return (null, Invalid("body", "is not a valid eval request: unknown, missing or malformed field."));
        }
        catch (BadHttpRequestException ex)
        {
            return (null, Results.StatusCode(ex.StatusCode));
        }

        return body is null ? (null, Invalid("body", "is required.")) : (body, null);
    }

    /// <summary>The <c>overrides.cache_mode</c> check shared by both eval routes; null when valid or absent.</summary>
    internal static IResult? CheckCacheMode(JsonElement? supplied, LlmCacheSettings? cacheSettings, out LlmCacheMode? cacheMode)
    {
        cacheMode = null;
        if (supplied is not { } suppliedMode)
        {
            return null;
        }

        if (suppliedMode.ValueKind != JsonValueKind.String
            || !LlmCacheModes.TryParse(suppliedMode.GetString(), out var parsedMode))
        {
            return Invalid("overrides.cache_mode", "must be one of off, read_write, read_only, refresh.");
        }

        // A replay host serves its one mode only: a request cannot ask for a write, a refresh or a bypass (T-06-13).
        if (cacheSettings is { Locked: true } && parsedMode != cacheSettings.DefaultMode)
        {
            return Invalid(
                "overrides.cache_mode",
                $"this host replays recorded answers only: must be {LlmCacheModes.ToWire(cacheSettings.DefaultMode)}.");
        }

        // A request can never switch on a cache the host does not have (T-03-09).
        if (parsedMode != LlmCacheMode.Off && cacheSettings is null)
        {
            return Invalid("overrides.cache_mode", "needs a response cache: this host runs with the cache off.");
        }

        cacheMode = parsedMode;
        return null;
    }

    /// <summary>
    /// The <c>overrides.replicate_salt</c> check shared by both eval routes. The salt only perturbs the cache key (D-27:
    /// a file name is the key digest, never the salt), but it is still a tight allow-list so nothing odd reaches a key,
    /// a log line or a span (T-03-08).
    /// </summary>
    internal static IResult? CheckReplicateSalt(JsonElement? supplied, out string? replicateSalt)
    {
        replicateSalt = null;
        if (supplied is not { } suppliedSalt)
        {
            return null;
        }

        if (suppliedSalt.ValueKind != JsonValueKind.String || !IsValidSalt(suppliedSalt.GetString()))
        {
            return Invalid(
                "overrides.replicate_salt",
                "must be 1 to 64 characters of A-Z, a-z, 0-9, '.', '_' or '-'.");
        }

        replicateSalt = suppliedSalt.GetString();
        return null;
    }

    /// <summary>
    /// The <c>overrides.model</c> check shared by both eval routes. Only a model the pricing table can price may be
    /// chosen (T-03-21, T-03-23): an unpriced model would spend with a null cost and slip past the runner's cost cap.
    /// The message never echoes the submitted id.
    /// </summary>
    internal static IResult? CheckModel(JsonElement? supplied, LlmPricingTable pricing, out string? model)
    {
        model = null;
        if (supplied is not { } suppliedModel)
        {
            return null;
        }

        if (suppliedModel.ValueKind != JsonValueKind.String
            || suppliedModel.GetString() is not { } modelId
            || string.IsNullOrWhiteSpace(modelId)
            || !pricing.CanPrice(modelId))
        {
            return Invalid(
                "overrides.model",
                $"must be a model id the pricing table can price (pricing version {pricing.Version}).");
        }

        model = modelId;
        return null;
    }

    /// <summary>
    /// Normally ASP.NET already started an activity that honours an inbound traceparent. When nothing did, starts one
    /// so the response always carries a real trace id; the caller stops the returned activity.
    /// </summary>
    internal static Activity? StartOwnedActivity(HttpContext context, string name)
    {
        if (Activity.Current is not null)
        {
            return null;
        }

        var owned = new Activity(name);
        if (ActivityContext.TryParse(context.Request.Headers["traceparent"].ToString(), null, out var parent))
        {
            owned.SetParentId(parent.TraceId, parent.SpanId, parent.TraceFlags);
        }

        owned.Start();
        return owned;
    }
}

/// <summary>
/// The request body. <see cref="ReferenceDate"/> is optional and stays a raw JSON value here so that a
/// wrongly typed date (a number, say) is reported as a <c>reference_date</c> problem like any other bad date.
/// </summary>
internal sealed record EvalRequest(
    string ContractVersion,
    string CaseId,
    EvalDocument Document,
    JsonElement? ReferenceDate = null,
    EvalOverrides? Overrides = null);

/// <summary>
/// Per-request overrides (D-29). Each member stays a raw JSON value so a wrongly typed value is reported against
/// its own <c>overrides.&lt;field&gt;</c> name, like <see cref="EvalRequest.ReferenceDate"/>.
/// </summary>
internal sealed record EvalOverrides(
    JsonElement? CacheMode = null,
    JsonElement? ReplicateSalt = null,
    JsonElement? PromptVersion = null,
    JsonElement? Model = null,
    JsonElement? MaxRepairs = null,
    JsonElement? Effort = null,
    JsonElement? MaxTokens = null,
    JsonElement? AccessKeyBarcode = null);

internal sealed record EvalDocument(string MediaType, string ContentBase64);

internal sealed record EvalResponse(
    string ContractVersion,
    string CaseId,
    string TraceId,
    EvalEffective Effective,
    EvalOutcome Outcome,
    IReadOnlyList<EvalAttempt> Attempts,
    EvalUsage Usage,
    string? CostUsd,
    [property: JsonPropertyName("cost_warning")] string? CostWarning,
    long LatencyMs,
    string? StopReason,
    string? ModelReturned,
    string? ProviderMessageId,
    string? IncurredCostUsd)
{
    public static EvalResponse From(
        string contractVersion,
        string caseId,
        string traceId,
        ExtractionResult result,
        long latencyMs,
        string pricingVersion,
        string cacheMode,
        string? replicateSalt)
    {
        var attempts = result.Attempts.Select(EvalAttempt.From).ToArray();
        var answered = result.Attempts.Where(a => a.Response is not null).Select(a => a.Response!).ToArray();

        // Top-level usage and cost are views of the attempt list: sums over the attempts that were answered.
        var usage = new EvalUsage(
            answered.Sum(r => r.Usage.InputTokens),
            answered.Sum(r => r.Usage.OutputTokens),
            answered.Sum(r => r.Usage.CacheReadTokens),
            answered.Sum(r => r.Usage.CacheWrite5mTokens),
            answered.Sum(r => r.Usage.CacheWrite1hTokens));

        // F8: an unpriced answered attempt makes the total unknown, never a partial sum or zero. With no
        // answered attempt there is nothing to price, so the cost is null without a warning.
        string? costUsd = null;
        string? costWarning = null;
        if (answered.Length > 0)
        {
            var unpriced = answered.FirstOrDefault(r => r.Cost?.AmountUsd is null);
            if (unpriced is null)
            {
                costUsd = answered.Sum(r => r.Cost!.AmountUsd!.Value).ToString("F8", CultureInfo.InvariantCulture);
            }
            else
            {
                costWarning = unpriced.Cost?.Warning;
            }
        }

        // Incurred cost (D-29): what the run paid the provider. It is unknown (null) as soon as one attempt's
        // is, a provider failure after an answered attempt included, so the runner charges its reserve.
        var incurredAmounts = result.Attempts.Select(EvalAttempt.IncurredAmount).ToArray();
        var incurredCostUsd = incurredAmounts.Any(a => a is null)
            ? null
            : incurredAmounts.Sum(a => a!.Value).ToString("F8", CultureInfo.InvariantCulture);

        var last = answered.Length > 0 ? answered[^1] : null;
        return new EvalResponse(
            contractVersion,
            caseId,
            traceId,
            new EvalEffective(
                result.ModelRequested,
                result.PromptVersion,
                result.RepairPromptVersion,
                result.MaxRepairs,
                result.Effort is { } usedEffort ? LlmEfforts.ToWire(usedEffort) : null,
                result.MaxTokens,
                result.SchemaSha256,
                LlmPricingVersions.Label(answered, pricingVersion),
                result.ReferenceDate.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture),
                cacheMode,
                replicateSalt,
                result.AccessKeyBarcode),
            EvalOutcome.From(result),
            attempts,
            usage,
            costUsd,
            costWarning,
            latencyMs,
            last is null ? null : EvalAttempt.StopReasonName(last),
            last?.ModelReturned,
            last?.ProviderMessageId,
            incurredCostUsd);
    }
}

internal sealed record EvalEffective(
    string Model,
    string PromptVersion,
    string RepairPromptVersion,
    int MaxRepairs,
    string? Effort,
    int MaxTokens,
    string SchemaSha256,
    string PricingVersion,
    string ReferenceDate,
    string CacheMode,
    string? ReplicateSalt,
    bool AccessKeyBarcode);

internal sealed record EvalOutcome(
    string Status,
    JsonNode? Invoice,
    IReadOnlyList<EvalFinding> Findings,
    EvalFailure? Failure,
    string? RawOutput,
    EvalKey? Key)
{
    /// <summary>The key evidence is null exactly when the barcode switch the request ran with was off (D-64).</summary>
    public static EvalOutcome From(ExtractionResult result) => new(
        result.Outcome.Status,
        EvalAttempt.InvoiceOf(result.Outcome),
        [.. result.Findings.Select(EvalFinding.From)],
        EvalAttempt.DescribeFailure(result.Outcome),
        result.RawOutput,
        result.AccessKeyBarcode && result.Key is { } key ? EvalKey.From(key) : null);
}

/// <summary>
/// Where the access key came from (D-01, D-11): the source, the model's own reading and the barcode decode. A key
/// source is null when the attempt produced no parsed candidate.
/// </summary>
internal sealed record EvalKey(string? KeySource, string? ModelAccessKey, EvalBarcode Barcode)
{
    public static EvalKey From(KeyEvidence evidence) => new(
        evidence.KeySource,
        evidence.ModelAccessKey,
        new EvalBarcode(
            JsonNamingPolicy.SnakeCaseLower.ConvertName(evidence.Barcode.Status.ToString()),
            evidence.Barcode.AccessKey,
            evidence.Barcode.Dpi,
            evidence.Barcode.Reason));
}

/// <summary>The barcode decode: <c>decoded</c> with a key and a resolution, or <c>unreadable</c> with one fixed reason.</summary>
internal sealed record EvalBarcode(string Status, string? AccessKey, int? Dpi, string? Reason);

internal sealed record EvalFinding(string Field, string RuleId, string Expected, string Actual, string Severity)
{
    public static EvalFinding From(ValidationFinding finding) => new(
        finding.Field,
        finding.RuleId,
        finding.Expected,
        finding.Actual,
        JsonNamingPolicy.SnakeCaseLower.ConvertName(finding.Severity.ToString()));
}

/// <summary>One model call. Usage, cost and latency are null when the call produced no response.</summary>
internal sealed record EvalAttempt(
    int Index,
    string Kind,
    string PromptVersion,
    string Status,
    string? RawOutput,
    JsonNode? Invoice,
    IReadOnlyList<EvalFinding> Findings,
    EvalUsage? Usage,
    string? CostUsd,
    [property: JsonPropertyName("cost_warning")] string? CostWarning,
    long? LatencyMs,
    string? StopReason,
    string? ModelReturned,
    string? ProviderMessageId,
    int? HttpAttempts,
    EvalFailure? Failure,
    EvalCache? Cache,
    string? IncurredCostUsd)
{
    /// <summary>
    /// What this attempt cost the caller (D-29): zero for a cache hit, for a cache miss that made no provider call and
    /// for a failure the provider rejected with a 4xx status other than 408 and 499 before any generation, when that was the call's
    /// only HTTP attempt (D-62), the notional cost for any other answered call (null when unpriced), null for every other failure,
    /// which may or may not have been billed.
    /// </summary>
    public static decimal? IncurredAmount(ExtractionAttempt attempt) =>
        attempt.Outcome is ExtractionOutcome.InfrastructureFailure failure
            ? IncurredCost.Of(
                attempt.Response,
                failure.Kind == LlmFailureKind.CacheMiss ? LlmFailureKind.CacheMiss : null,
                failure.HttpStatus,
                failure.HttpAttempts)
            : IncurredCost.Of(attempt.Response, null);

    public static EvalAttempt From(ExtractionAttempt attempt)
    {
        var response = attempt.Response;
        return new EvalAttempt(
            attempt.Index,
            JsonNamingPolicy.SnakeCaseLower.ConvertName(attempt.Kind.ToString()),
            attempt.PromptVersion,
            attempt.Outcome.Status,
            attempt.RawOutput,
            InvoiceOf(attempt.Outcome),
            [.. attempt.Findings.Select(EvalFinding.From)],
            response is null
                ? null
                : new EvalUsage(
                    response.Usage.InputTokens,
                    response.Usage.OutputTokens,
                    response.Usage.CacheReadTokens,
                    response.Usage.CacheWrite5mTokens,
                    response.Usage.CacheWrite1hTokens),
            response?.Cost?.AmountUsd?.ToString("F8", CultureInfo.InvariantCulture),
            response?.Cost?.Warning,
            response is null ? null : (long)response.Latency.TotalMilliseconds,
            response is null ? null : StopReasonName(response),
            response?.ModelReturned,
            response?.ProviderMessageId,
            response?.HttpAttempts,
            DescribeFailure(attempt.Outcome),
            response?.Cache is { } cache
                ? new EvalCache(
                    LlmCacheModes.ToWire(cache.Mode),
                    JsonNamingPolicy.SnakeCaseLower.ConvertName(cache.Status.ToString()),
                    cache.Key,
                    cache.Stored)
                : null,
            IncurredAmount(attempt)?.ToString("F8", CultureInfo.InvariantCulture));
    }

    public static string StopReasonName(LlmResponse response) =>
        JsonNamingPolicy.SnakeCaseLower.ConvertName(response.StopReason.ToString());

    /// <summary>The invoice a client can inspect: the parsed one on success, the candidate when validation failed.</summary>
    public static JsonNode? InvoiceOf(ExtractionOutcome outcome) => outcome switch
    {
        ExtractionOutcome.Success success => JsonSerializer.SerializeToNode(success.Invoice, Wire.Options),
        ExtractionOutcome.ValidationFailed failed => JsonSerializer.SerializeToNode(failed.Candidate, Wire.Options),
        _ => null,
    };

    public static EvalFailure? DescribeFailure(ExtractionOutcome outcome) => outcome switch
    {
        ExtractionOutcome.InfrastructureFailure f => new EvalFailure(
            JsonNamingPolicy.SnakeCaseLower.ConvertName(f.Kind.ToString()),
            f.HttpStatus,
            f.RequestId,
            f.Message),
        ExtractionOutcome.SchemaInvalid s => new EvalFailure("schema_invalid", null, null, s.Error),
        ExtractionOutcome.Refused r => new EvalFailure("refused", null, null, r.Detail ?? string.Empty),
        ExtractionOutcome.Truncated => new EvalFailure("truncated", null, null, "The model hit the output token cap."),
        _ => null,
    };
}

internal sealed record EvalFailure(string Kind, int? HttpStatus, string? RequestId, string Message);

/// <summary>What the response cache did for one attempt (D-29); the attempt's <c>cache</c> is null when none was consulted.</summary>
internal sealed record EvalCache(string Mode, string Status, string Key, bool Stored);

internal sealed record EvalUsage(
    long InputTokens,
    long OutputTokens,
    long CacheReadTokens,
    [property: JsonPropertyName("cache_write_5m_tokens")] long CacheWrite5mTokens,
    [property: JsonPropertyName("cache_write_1h_tokens")] long CacheWrite1hTokens);

/// <summary>
/// The one rule for what a model call cost the caller (D-29), shared by extraction attempts and decision steps: zero
/// for a cache hit, for a cache miss that made no provider call and for a failure with a known 4xx status other than
/// 408 and 499 that ended a call of one HTTP attempt (the provider rejected the request before generating anything, so
/// it cannot have been billed; D-62; a request timeout or a closed client connection may already have been processed,
/// and an earlier attempt of a retried call may have been billed, so a 4xx after a retry is unknown), the notional cost
/// for any other answered call (null when unpriced), null for every other failure (5xx, timeout, connection error,
/// unknown status), which may or may not have been billed.
/// </summary>
internal static class IncurredCost
{
    /// <param name="response">The answered call, or null when it produced no response.</param>
    /// <param name="failureKind">The failure kind when there was no response; <see cref="LlmFailureKind.CacheMiss"/> counts as free.</param>
    /// <param name="httpStatus">The HTTP status of the failure when the provider answered with one; 400 to 499 counts as free, except 408 and 499.</param>
    /// <param name="httpAttempts">
    /// The HTTP attempts the failed call made. The status is the last attempt's only, so a 4xx is free only when it was
    /// the single attempt; after a retry an earlier attempt may have been billed (WR-06).
    /// </param>
    public static decimal? Of(LlmResponse? response, LlmFailureKind? failureKind, int? httpStatus = null, int httpAttempts = 1)
    {
        if (response is null)
        {
            return failureKind == LlmFailureKind.CacheMiss
                || (httpAttempts == 1 && httpStatus is >= 400 and < 500 and not 408 and not 499)
                ? 0m
                : null;
        }

        return response.Cache?.Status == LlmCacheStatus.Hit ? 0m : response.Cost?.AmountUsd;
    }
}
