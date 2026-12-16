using System.Net;
using Carimbo.Llm;
using Microsoft.Extensions.DependencyInjection;
using Xunit;
using static Carimbo.Api.Tests.EvalEndpointTests;

namespace Carimbo.Api.Tests;

/// <summary>
/// D-22, D-20 (Phase 2 WR-05, Phase 1 IN-03): the host disposes the gateway it created from a factory or a type, and
/// never an instance a test supplied. Each test resolves <see cref="ILlmGateway"/> before disposing the host, because
/// the container disposes only a singleton it built and that was resolved before shutdown.
/// </summary>
public class GatewayDisposalTests
{
    [Fact]
    public async Task A_gateway_registered_by_factory_is_disposed_once_with_the_host()
    {
        var disposals = new DisposeCounter();
        var host = await TestHost.StartAsync(
            "Development",
            Key,
            gateway: null,
            configureServices: services => services.AddSingleton<ILlmGateway>(_ => new DisposeCountingGateway(disposals)));

        var response = await host.PostAsync(Body(), Key);
        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        Assert.NotNull(host.App.Services.GetRequiredService<ILlmGateway>());
        Assert.Equal(0, disposals.Count);

        await host.DisposeAsync();

        Assert.Equal(1, disposals.Count);
    }

    [Fact]
    public async Task A_gateway_registered_by_type_is_disposed_once_with_the_host()
    {
        var disposals = new DisposeCounter();
        var host = await TestHost.StartAsync(
            "Development",
            Key,
            gateway: null,
            configureServices: services =>
            {
                services.AddSingleton(disposals);
                services.AddSingleton<ILlmGateway, DisposeCountingGateway>();
            });

        Assert.NotNull(host.App.Services.GetRequiredService<ILlmGateway>());
        Assert.Equal(0, disposals.Count);

        await host.DisposeAsync();

        Assert.Equal(1, disposals.Count);
    }

    [Fact]
    public async Task A_supplied_gateway_instance_is_never_disposed_by_the_host()
    {
        var disposals = new DisposeCounter();
        var supplied = new DisposeCountingGateway(disposals);
        var host = await TestHost.StartAsync("Development", Key, supplied);

        Assert.NotNull(host.App.Services.GetRequiredService<ILlmGateway>());

        await host.DisposeAsync();

        Assert.Equal(0, disposals.Count);
    }

    private sealed class DisposeCounter
    {
        private int count;

        public int Count => Volatile.Read(ref count);

        public void Increment() => Interlocked.Increment(ref count);
    }

    /// <summary>Answers with a valid invoice like the scripted gateway and counts its <see cref="Dispose"/> calls.</summary>
    private sealed class DisposeCountingGateway(DisposeCounter disposals) : ILlmGateway, IDisposable
    {
        public Task<LlmResponse> CompleteAsync(LlmRequest request, CancellationToken cancellationToken) =>
            Task.FromResult(Response(ValidInvoiceJson()));

        public void Dispose() => disposals.Increment();
    }
}
