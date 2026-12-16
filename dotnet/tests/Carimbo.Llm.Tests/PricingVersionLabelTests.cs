using Carimbo.Llm;
using Xunit;

namespace Carimbo.Llm.Tests;

public class PricingVersionLabelTests
{
    private const string Host = "host-table";

    [Fact]
    public void No_responses_give_the_host_version()
    {
        Assert.Equal(Host, LlmPricingVersions.Label([], Host));
    }

    [Fact]
    public void Responses_without_a_cost_give_the_host_version()
    {
        Assert.Equal(Host, LlmPricingVersions.Label([Response(null), Response(null)], Host));
    }

    [Fact]
    public void One_version_repeated_is_reported_as_is()
    {
        Assert.Equal("b", LlmPricingVersions.Label([Priced("b"), Priced("b")], Host));
    }

    [Fact]
    public void Several_versions_are_distinct_sorted_ordinally_and_joined_without_spaces()
    {
        Assert.Equal("mixed:a,b", LlmPricingVersions.Label([Priced("b"), Priced("a"), Priced("b")], Host));
        Assert.Equal("mixed:B,a", LlmPricingVersions.Label([Priced("a"), Priced("B")], Host));
    }

    [Fact]
    public void An_unpriced_response_alone_gives_the_host_version()
    {
        Assert.Equal(Host, LlmPricingVersions.Label([Unpriced("a")], Host));
    }

    [Fact]
    public void An_unpriced_response_next_to_a_priced_one_does_not_count()
    {
        Assert.Equal("b", LlmPricingVersions.Label([Unpriced("a"), Priced("b")], Host));
    }

    [Fact]
    public void An_empty_version_does_not_count()
    {
        Assert.Equal(Host, LlmPricingVersions.Label([Priced(string.Empty)], Host));
        Assert.Equal("b", LlmPricingVersions.Label([Priced(string.Empty), Priced("b")], Host));
    }

    private static LlmResponse Priced(string version) => Response(new LlmCost(0.01m, version, null));

    private static LlmResponse Unpriced(string version) => Response(new LlmCost(null, version, "unpriced_model:x"));

    private static LlmResponse Response(LlmCost? cost) =>
        new(
            "text",
            LlmStopReason.EndTurn,
            null,
            new LlmUsage(1, 1, 0, 0, 0),
            "model",
            "model",
            "msg_1",
            TimeSpan.FromMilliseconds(1),
            1)
        {
            Cost = cost,
        };
}
