namespace Carimbo.Llm;

/// <summary>
/// The gateway of a replay-only host (D-11, D-12): it holds no provider client and no key, so no provider call is
/// possible. The response cache sits in front of it and answers first; a call that reaches it is a miss, and a miss is a
/// typed <see cref="LlmFailureKind.CacheMiss"/> failure, never a request to a provider.
/// </summary>
public sealed class ReplayOnlyLlmGateway : ILlmGateway
{
    public Task<LlmResponse> CompleteAsync(LlmRequest request, CancellationToken cancellationToken) =>
        throw new LlmGatewayException(LlmFailureKind.CacheMiss, "replay mode: no provider call is possible");
}
