using Carimbo.Domain;
using Xunit;

namespace Carimbo.Agent.Tests;

/// <summary>
/// The recipient guard (AGT-07, D-04, D-05, D-65): code rejects an approve for an invoice addressed to another
/// company, over the in-process Tools host and the committed decision cases.
/// </summary>
public class RecipientGuardTests
{
    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private static ScriptedGateway Model(string caseId, Decision answer) => new((step, request) => step == 0
        ? Scripts.ToolUse(request, [.. Scripts.FourCalls(caseId)])
        : Scripts.Answer(request, answer));

    [Fact]
    public async Task Dc004_approved_by_the_model_is_rejected_by_the_recipient_guard()
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var model = Model("dc-004", Scripts.Approve());
        var runner = new AgentRunner(model, host.Toolbox(), new AgentSettings(), AgentContract.Default);

        var result = await runner.DecideAsync("dc-004", AgentOverrides.None, Ct);

        Assert.Equal(AgentStatus.Decided, result.Status);
        Assert.Equal(DecisionOutcome.Reject, result.Decision!.Outcome);
        Assert.Equal(DecisionCause.None, result.Decision.Cause);
        Assert.Equal(AgentDecidedBy.RecipientGuard, result.DecidedBy);
        Assert.Equal(Scripts.Json(Scripts.Approve()), Scripts.Json(result.ModelDecision!));
        Assert.Null(result.ToolFailure);

        var guard = result.RecipientGuard!;
        Assert.Equal("69979991000100", guard.RecipientTaxId);
        Assert.Equal("CARIMBO0000177", guard.BuyerCnpj);
        Assert.False(guard.Matched);
        Assert.True(guard.Overridden);
        Assert.Equal("get_invoice", guard.InvoiceCall.Name);
        Assert.Equal("get_policy", guard.PolicyCall.Name);
        Assert.All([guard.InvoiceCall, guard.PolicyCall], call =>
        {
            Assert.Equal("guard", call.Source);
            Assert.Equal("ok", call.Outcome);
        });

        // The status guard still ran and did not change the verdict.
        Assert.Equal("success", result.Guard!.ExtractionStatus);
        Assert.False(result.Guard.Overridden);

        Assert.Equal(2, model.Calls);
    }
}
