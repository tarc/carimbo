using Xunit;

namespace Carimbo.Llm.Tests;

public sealed class ProbeBudgetTests
{
    private const decimal Reserve = 0.03m;

    [Fact]
    public void A_priced_answer_is_spend_and_assumes_nothing()
    {
        var budget = new ProbeBudget(0.25m, Reserve);

        budget.Answered(0.0125m);

        Assert.Equal(0.0125m, budget.Spent);
        Assert.Equal(0m, budget.Assumed);
    }

    [Fact]
    public void An_unpriced_answer_is_charged_the_reserve_not_counted_as_free()
    {
        var budget = new ProbeBudget(0.25m, Reserve);

        budget.Answered(null);

        Assert.Equal(0m, budget.Spent);
        Assert.Equal(Reserve, budget.Assumed);
    }

    [Theory]
    [InlineData(null)]
    [InlineData(500)]
    [InlineData(529)]
    [InlineData(408)]
    [InlineData(499)]
    public void A_failure_that_may_have_been_billed_is_charged_the_reserve(int? httpStatus)
    {
        var budget = new ProbeBudget(0.25m, Reserve);

        budget.Failed(httpStatus);

        Assert.Equal(Reserve, budget.Assumed);
        Assert.Equal(0m, budget.Spent);
    }

    [Theory]
    [InlineData(400)]
    [InlineData(401)]
    [InlineData(403)]
    [InlineData(429)]
    public void A_provider_rejection_with_a_4xx_status_is_free(int httpStatus)
    {
        var budget = new ProbeBudget(0.25m, Reserve);

        budget.Failed(httpStatus);

        Assert.Equal(0m, budget.Assumed);
        Assert.Equal(0m, budget.Committed);
    }

    [Theory]
    [InlineData(400)]
    [InlineData(429)]
    public void A_4xx_that_ends_a_retried_call_is_charged_the_reserve(int httpStatus)
    {
        var budget = new ProbeBudget(0.25m, Reserve);

        // An earlier attempt of the same call may have been billed (WR-06).
        budget.Failed(httpStatus, httpAttempts: 2);

        Assert.Equal(Reserve, budget.Assumed);
        Assert.Equal(0m, budget.Spent);
    }

    [Fact]
    public void Assumed_reserves_count_against_the_budget_before_the_next_call()
    {
        var budget = new ProbeBudget(0.10m, Reserve);

        // Three timeouts: each may have been billed, though nothing was recorded as spend.
        budget.Failed(null);
        budget.Failed(null);
        Assert.True(budget.CanSend); // 0.06 + 0.03 = 0.09 <= 0.10
        budget.Failed(null);

        Assert.Equal(0m, budget.Spent);
        Assert.False(budget.CanSend); // 0.09 + 0.03 > 0.10
        Assert.True(budget.Within);
    }

    [Fact]
    public void Spend_and_assumed_together_decide_whether_the_budget_holds()
    {
        var budget = new ProbeBudget(0.25m, Reserve);

        budget.Answered(0.20m);
        budget.Failed(null);

        Assert.False(budget.CanSend);
        Assert.Equal(0.23m, budget.Committed);
    }
}
