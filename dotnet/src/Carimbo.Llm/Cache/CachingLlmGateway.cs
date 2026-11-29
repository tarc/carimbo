namespace Carimbo.Llm;

/// <summary>
/// The request-hash response cache (LLM-04, LLM-05, D-19) as a decorator over any <see cref="ILlmGateway"/>.
/// Compose it outside cost accounting so the stored answer carries its original cost; a hit then replays
/// latency, usage and cost as recorded while reporting zero HTTP attempts, so replay is never mistaken for spend.
/// D-54: an end_turn, tool_use, max_tokens or refusal answer is stored, so a replay reproduces refused and
/// truncated outcomes; stop_sequence and other answers are never stored. Only a replay sees an incomplete answer:
/// <see cref="LlmCacheMode.ReadOnly"/> serves any entry, <see cref="LlmCacheMode.ReadWrite"/> serves only an
/// end_turn or tool_use entry and otherwise calls the provider and overwrites the entry, and
/// <see cref="LlmCacheMode.Refresh"/> never overwrites an end_turn or tool_use entry with a refusal or truncation.
/// A tool_use answer is a complete answer: the request that follows it carries the blocks and tool results and so
/// has its own key.
/// </summary>
public sealed class CachingLlmGateway(
    ILlmGateway inner,
    LlmCacheStore store,
    LlmCacheMode defaultMode,
    TimeProvider timeProvider) : ILlmGateway
{
    public async Task<LlmResponse> CompleteAsync(LlmRequest request, CancellationToken cancellationToken)
    {
        var mode = request.CacheMode ?? defaultMode;
        if (mode == LlmCacheMode.Off)
        {
            return await inner.CompleteAsync(request, cancellationToken).ConfigureAwait(false);
        }

        var key = LlmCacheKey.Compute(request);

        // read_only replays any stored answer; read_write serves only a complete one and re-asks the model otherwise,
        // so a stored refusal or truncation never stands in for a new run's answer (D-13, D-54).
        if (mode != LlmCacheMode.Refresh
            && store.TryRead(key, out var entry)
            && (mode == LlmCacheMode.ReadOnly || IsServable(entry.Response.StopReason)))
        {
            return entry.Response with
            {
                HttpAttempts = 0,
                Cache = new LlmCacheInfo(mode, LlmCacheStatus.Hit, key, Stored: false),
            };
        }

        if (mode == LlmCacheMode.ReadOnly)
        {
            throw new LlmGatewayException(
                LlmFailureKind.CacheMiss,
                $"No cache entry for key {key}; read_only makes no provider call.");
        }

        var response = await inner.CompleteAsync(request, cancellationToken).ConfigureAwait(false);
        var stored = TryStore(key, request, response, mode);
        var status = mode == LlmCacheMode.Refresh ? LlmCacheStatus.Refresh : LlmCacheStatus.Miss;
        return response with { Cache = new LlmCacheInfo(mode, status, key, stored) };
    }

    private static bool IsStorable(LlmStopReason reason) =>
        reason is LlmStopReason.EndTurn or LlmStopReason.ToolUse or LlmStopReason.Refusal or LlmStopReason.MaxTokens;

    private static bool IsServable(LlmStopReason reason) =>
        reason is LlmStopReason.EndTurn or LlmStopReason.ToolUse;

    private bool TryStore(string key, LlmRequest request, LlmResponse response, LlmCacheMode mode)
    {
        if (!IsStorable(response.StopReason))
        {
            return false;
        }

        // Refresh never degrades a complete answer: an incomplete one replaces only an absent or incomplete entry.
        if (mode == LlmCacheMode.Refresh
            && !IsServable(response.StopReason)
            && store.TryRead(key, out var existing)
            && IsServable(existing.Response.StopReason))
        {
            return false;
        }

        try
        {
            // The entry holds the response as the provider call produced it; the cache report is per call.
            store.Write(new LlmCacheEntry(key, LlmCacheKeyFields.From(request), timeProvider.GetUtcNow(), response with { Cache = null }));
            return true;
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            // A paid answer is not thrown away because the cache directory misbehaved; Stored false tells the caller.
            return false;
        }
    }
}
