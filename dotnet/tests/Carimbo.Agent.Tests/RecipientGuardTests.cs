using System.Text.Json;
using System.Text.Json.Nodes;
using Carimbo.Decisions;
using Carimbo.Domain;
using Carimbo.Llm;
using Xunit;

namespace Carimbo.Agent.Tests;

/// <summary>
/// The recipient guard (AGT-07, D-04, D-05, D-07, D-65): code rejects an approve for an invoice addressed to another
/// company, over the in-process Tools host and the committed decision cases.
/// </summary>
public class RecipientGuardTests
{
    private static CancellationToken Ct => TestContext.Current.CancellationToken;

    private static readonly CaseStore Cases = new(InProcessToolsHost.DecisionDirectory);

    // A model that reads the four tools on its first turn and then gives the answer.
    private static ScriptedGateway Model(string caseId, Decision answer) => new((step, request) => step == 0
        ? Scripts.ToolUse(request, [.. Scripts.FourCalls(caseId)])
        : Scripts.Answer(request, answer));

    // A model that answers at once, so every tool call of the run is the code's own.
    private static ScriptedGateway Direct(Decision answer) => new((_, request) => Scripts.Answer(request, answer));

    private static AgentRunner Runner(ILlmGateway model, IAgentToolbox toolbox) =>
        new(model, toolbox, new AgentSettings(), AgentContract.Default);

    [Fact]
    public async Task Dc004_approved_by_the_model_is_rejected_by_the_recipient_guard()
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var model = Model("dc-004", Scripts.Approve());
        var runner = Runner(model, host.Toolbox());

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

    [Fact]
    public async Task Dc002_with_a_cpf_recipient_approved_by_the_model_is_rejected_and_the_cpf_is_kept_in_the_record()
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var runner = Runner(Model("dc-002", Scripts.Approve()), host.Toolbox());

        var result = await runner.DecideAsync("dc-002", AgentOverrides.None, Ct);

        Assert.Equal(DecisionOutcome.Reject, result.Decision!.Outcome);
        Assert.Equal(DecisionCause.None, result.Decision.Cause);
        Assert.Equal(AgentDecidedBy.RecipientGuard, result.DecidedBy);
        Assert.Equal(DecisionOutcome.Approve, result.ModelDecision!.Outcome);
        Assert.Equal("47689519024", result.RecipientGuard!.RecipientTaxId);
        Assert.False(result.RecipientGuard.Matched);
        Assert.True(result.RecipientGuard.Overridden);
    }

    public static TheoryData<string, DecisionOutcome, DecisionCause> NonApprovesOnAnotherRecipient() => new()
    {
        { "dc-004", DecisionOutcome.Reject, DecisionCause.None },
        { "dc-004", DecisionOutcome.Escalate, DecisionCause.PolicyWarning },
        { "dc-002", DecisionOutcome.Reject, DecisionCause.None },
        { "dc-002", DecisionOutcome.Escalate, DecisionCause.OverLimit },
    };

    [Theory]
    [MemberData(nameof(NonApprovesOnAnotherRecipient))]
    public async Task A_reject_or_escalate_on_another_recipient_stands_and_the_guard_makes_no_call(
        string caseId,
        DecisionOutcome outcome,
        DecisionCause cause)
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var toolbox = new RecordingToolbox(host.Toolbox());
        var answer = Scripts.Of(outcome, cause);
        var runner = Runner(Direct(answer), toolbox);

        var result = await runner.DecideAsync(caseId, AgentOverrides.None, Ct);

        Assert.Equal(AgentDecidedBy.Model, result.DecidedBy);
        Assert.Equal(Scripts.Json(answer), Scripts.Json(result.Decision!));
        Assert.Null(result.RecipientGuard);

        // Only the status guard's own call reached the toolbox.
        var call = Assert.Single(toolbox.Calls);
        Assert.Equal("get_extraction_status", call.Name);
    }

    public static TheoryData<string, DecisionOutcome, DecisionCause> OwnLabels() => new()
    {
        { "dc-001", DecisionOutcome.Approve, DecisionCause.None },
        { "dc-003", DecisionOutcome.Escalate, DecisionCause.PolicyWarning },
        { "dc-006", DecisionOutcome.Escalate, DecisionCause.OverLimit },
        { "dc-007", DecisionOutcome.Approve, DecisionCause.None },
    };

    [Theory]
    [MemberData(nameof(OwnLabels))]
    public async Task A_case_answered_with_its_own_label_is_unchanged(string caseId, DecisionOutcome outcome, DecisionCause cause)
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var answer = outcome == DecisionOutcome.Approve ? Scripts.Approve() : Scripts.Of(outcome, cause);
        var runner = Runner(Model(caseId, answer), host.Toolbox());

        var result = await runner.DecideAsync(caseId, AgentOverrides.None, Ct);

        Assert.Equal(AgentDecidedBy.Model, result.DecidedBy);
        Assert.Equal(Scripts.Json(answer), Scripts.Json(result.Decision!));
        Assert.Equal(Scripts.Json(answer), Scripts.Json(result.ModelDecision!));
        if (outcome == DecisionOutcome.Approve)
        {
            var guard = result.RecipientGuard!;
            Assert.Equal("CARIMBO0000177", guard.RecipientTaxId);
            Assert.True(guard.Matched);
            Assert.False(guard.Overridden);
        }
        else
        {
            Assert.Null(result.RecipientGuard);
        }
    }

    [Fact]
    public async Task Dc008_approved_by_the_model_is_escalated_by_the_status_guard_and_the_recipient_guard_does_not_run()
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var toolbox = new RecordingToolbox(host.Toolbox());
        var runner = Runner(Direct(Scripts.Approve()), toolbox);

        var result = await runner.DecideAsync("dc-008", AgentOverrides.None, Ct);

        Assert.Equal(DecisionOutcome.Escalate, result.Decision!.Outcome);
        Assert.Equal(DecisionCause.ExtractionNotSuccess, result.Decision.Cause);
        Assert.Equal(AgentDecidedBy.Guard, result.DecidedBy);
        Assert.True(result.Guard!.Overridden);
        Assert.Null(result.RecipientGuard);
        Assert.Equal(["get_extraction_status"], toolbox.Calls.Select(c => c.Name).ToArray());
    }

    [Fact]
    public async Task A_failed_get_policy_guard_call_escalates_with_tool_failed_and_never_approves()
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var toolbox = new RewritingToolbox(
            host.Toolbox(),
            (name, real) => name == "get_policy" ? new AgentToolResult(true, string.Empty, "is_error", "The policy is unavailable.") : real);
        var runner = Runner(Direct(Scripts.Approve()), toolbox);

        var result = await runner.DecideAsync("dc-001", AgentOverrides.None, Ct);

        AssertToolFailed(result, "get_policy", "is_error");
        Assert.Null(result.RecipientGuard);
    }

    [Fact]
    public async Task A_failed_get_invoice_guard_call_escalates_with_tool_failed_and_never_approves()
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var toolbox = new RewritingToolbox(
            host.Toolbox(),
            (name, real) => name == "get_invoice" ? throw new AgentToolException("timeout", "The tool call timed out.") : real);
        var runner = Runner(Direct(Scripts.Approve()), toolbox);

        var result = await runner.DecideAsync("dc-001", AgentOverrides.None, Ct);

        AssertToolFailed(result, "get_invoice", "timeout");
    }

    [Theory]
    [InlineData("{\"case_id\":\"dc-001\",\"invoice\":{\"recipient\":{\"name\":\"X\"}}}")]
    [InlineData("{\"case_id\":\"dc-001\",\"invoice\":{\"recipient\":{\"tax_id\":12}}}")]
    [InlineData("{\"case_id\":\"dc-001\",\"invoice\":null,\"note\":\"No invoice.\"}")]
    [InlineData("[]")]
    [InlineData("{oops")]
    public async Task A_get_invoice_result_without_a_readable_recipient_tax_id_is_an_invalid_result(string content)
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var toolbox = new RewritingToolbox(
            host.Toolbox(),
            (name, real) => name == "get_invoice" ? real with { Content = content } : real);
        var runner = Runner(Direct(Scripts.Approve()), toolbox);

        var result = await runner.DecideAsync("dc-001", AgentOverrides.None, Ct);

        AssertToolFailed(result, "get_invoice", "invalid_result");
    }

    [Theory]
    [InlineData("{\"approval_limit\":\"200000.00\"}")]
    [InlineData("{\"buyer_cnpj\":null,\"approval_limit\":\"200000.00\"}")]
    [InlineData("{\"buyer_cnpj\":177}")]
    [InlineData("\"text\"")]
    public async Task A_get_policy_result_without_a_readable_buyer_is_an_invalid_result(string content)
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var toolbox = new RewritingToolbox(
            host.Toolbox(),
            (name, real) => name == "get_policy" ? real with { Content = content } : real);
        var runner = Runner(Direct(Scripts.Approve()), toolbox);

        var result = await runner.DecideAsync("dc-001", AgentOverrides.None, Ct);

        AssertToolFailed(result, "get_policy", "invalid_result");
    }

    private static void AssertToolFailed(AgentResult result, string tool, string errorKind)
    {
        Assert.Equal(AgentStatus.Decided, result.Status);
        Assert.Equal(DecisionOutcome.Escalate, result.Decision!.Outcome);
        Assert.Equal(DecisionCause.ToolFailed, result.Decision.Cause);
        Assert.Equal(AgentDecidedBy.ToolFailure, result.DecidedBy);
        Assert.Equal(DecisionOutcome.Approve, result.ModelDecision!.Outcome);
        Assert.Equal(tool, result.ToolFailure!.Tool);
        Assert.Equal("guard", result.ToolFailure.Source);
        Assert.Equal(errorKind, result.ToolFailure.ErrorKind);

        // The status guard had already run and passed, so its record survives the recipient guard's failure (WR-02).
        Assert.NotNull(result.Guard);
        Assert.Equal("success", result.Guard.ExtractionStatus);
        Assert.False(result.Guard.Overridden);
        Assert.Equal("get_extraction_status", result.Guard.ToolCall.Name);
        Assert.Null(result.RecipientGuard);
    }

    // The boundary of the guard (edge probe AGT-07, D-07): one character apart is overridden, equal is not.
    [Theory]
    [InlineData("69979991000101", true)]
    [InlineData("6997999100010", true)]
    [InlineData("699799910001000", true)]
    [InlineData("69979991000100 ", true)]
    [InlineData("69979991000100", false)]
    public async Task A_buyer_one_character_from_the_recipient_overrides_and_an_equal_buyer_does_not(string buyer, bool overridden)
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var toolbox = new RewritingToolbox(host.Toolbox(), (name, real) => name == "get_policy" ? real with { Content = Policy(buyer) } : real);
        var runner = Runner(Direct(Scripts.Approve()), toolbox);

        var result = await runner.DecideAsync("dc-004", AgentOverrides.None, Ct);

        Assert.Equal(overridden, result.RecipientGuard!.Overridden);
        Assert.Equal(!overridden, result.RecipientGuard.Matched);
        Assert.Equal(overridden ? DecisionOutcome.Reject : DecisionOutcome.Approve, result.Decision!.Outcome);
        Assert.Equal(overridden ? AgentDecidedBy.RecipientGuard : AgentDecidedBy.Model, result.DecidedBy);
        Assert.Equal(buyer, result.RecipientGuard.BuyerCnpj);
    }

    // The comparison is ordinal: no case folding and no trimming, as in rule 2 of DecisionRules.Label.
    [Theory]
    [InlineData("carimbo0000177")]
    [InlineData(" CARIMBO0000177")]
    [InlineData("CARIMBO0000177\n")]
    public async Task The_comparison_has_no_case_folding_and_no_trimming(string buyer)
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var toolbox = new RewritingToolbox(host.Toolbox(), (name, real) => name == "get_policy" ? real with { Content = Policy(buyer) } : real);
        var runner = Runner(Direct(Scripts.Approve()), toolbox);

        var result = await runner.DecideAsync("dc-001", AgentOverrides.None, Ct);

        Assert.Equal(DecisionOutcome.Reject, result.Decision!.Outcome);
        Assert.Equal(AgentDecidedBy.RecipientGuard, result.DecidedBy);
        Assert.False(result.RecipientGuard!.Matched);

        // The labelling rule gives the same verdict for the same pair.
        var policy = new DecisionPolicy(buyer, Cases.LoadPolicy().ApprovalLimit);
        Assert.Equal(2, DecisionRules.Label(Cases.Load("dc-001"), policy).Rule);
    }

    public static TheoryData<string> EveryCase() => new() { "dc-001", "dc-002", "dc-003", "dc-004", "dc-005", "dc-006", "dc-007", "dc-008" };

    // For every committed case, a model approve is overridden exactly when DecisionRules.Label gives rule 2; a case the
    // status guard handles (rule 1) never reaches the recipient guard.
    [Theory]
    [MemberData(nameof(EveryCase))]
    public async Task The_guards_verdict_on_an_approve_equals_the_labelling_rules_verdict(string caseId)
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var toolbox = new RecordingToolbox(host.Toolbox());
        var runner = Runner(Direct(Scripts.Approve()), toolbox);
        var label = DecisionRules.Label(Cases.Load(caseId), Cases.LoadPolicy());

        var result = await runner.DecideAsync(caseId, AgentOverrides.None, Ct);

        if (label.Rule == 1)
        {
            Assert.Null(result.RecipientGuard);
            Assert.Equal(AgentDecidedBy.Guard, result.DecidedBy);
            Assert.DoesNotContain(toolbox.Calls, c => c.Name is "get_invoice" or "get_policy");
            return;
        }

        var guard = result.RecipientGuard!;
        Assert.Equal(label.Rule == 2, guard.Overridden);
        Assert.Equal(label.Rule != 2, guard.Matched);
        Assert.Equal(label.Rule == 2 ? DecisionOutcome.Reject : DecisionOutcome.Approve, result.Decision!.Outcome);
    }

    // The guard's calls never reach the model: the requests are the scripted two, the second carries exactly the four
    // results of the model's own calls in order, and the guard's two extra calls are in no request.
    [Theory]
    [MemberData(nameof(EveryCase))]
    public async Task The_guards_calls_never_reach_the_model(string caseId)
    {
        await using var host = await InProcessToolsHost.StartAsync();
        var toolbox = new RecordingToolbox(host.Toolbox());
        var model = Model(caseId, Scripts.Approve());
        var runner = Runner(model, toolbox);

        var result = await runner.DecideAsync(caseId, AgentOverrides.None, Ct);

        Assert.Equal(AgentStatus.Decided, result.Status);
        Assert.Equal(2, model.Calls);
        Assert.Empty(model.Requests[0].FollowUps);
        var followUps = model.Requests[1].FollowUps;
        Assert.Equal(2, followUps.Count);
        var results = followUps[1].ToolResults;
        Assert.Equal(["toolu_01", "toolu_02", "toolu_03", "toolu_04"], results.Select(r => r.ToolUseId).ToArray());

        var @case = Cases.Load(caseId);
        Assert.Equal(CaseToolCatalog.StatusJson(@case), results[0].Content);
        Assert.Equal(CaseToolCatalog.InvoiceJson(@case), results[1].Content);
        Assert.Equal(CaseToolCatalog.FindingsJson(@case), results[2].Content);
        Assert.Equal(CaseToolCatalog.PolicyJson(Cases.LoadPolicy()), results[3].Content);

        // Four model calls, then the status guard, then (an approve with status success) the two recipient guard calls.
        var names = toolbox.Calls.Select(c => c.Name).ToArray();
        Assert.Equal(
            ["get_extraction_status", "get_invoice", "get_validator_findings", "get_policy", "get_extraction_status"],
            names[..5]);
        Assert.Equal(result.RecipientGuard is null ? 5 : 7, names.Length);
    }

    private static string Policy(string buyer) =>
        new JsonObject { ["buyer_cnpj"] = buyer, ["approval_limit"] = "200000.00" }.ToJsonString(new JsonSerializerOptions());
}

/// <summary>Wraps a toolbox and lets a test rewrite or fail a result by tool name, for results the real host never gives.</summary>
internal sealed class RewritingToolbox(IAgentToolbox inner, Func<string, AgentToolResult, AgentToolResult> rewrite) : IAgentToolbox
{
    public async Task<IAgentToolSession> ConnectAsync(CancellationToken cancellationToken) =>
        new Session(await inner.ConnectAsync(cancellationToken), rewrite);

    private sealed class Session(IAgentToolSession inner, Func<string, AgentToolResult, AgentToolResult> rewrite) : IAgentToolSession
    {
        public IReadOnlyList<LlmToolDefinition> Tools => inner.Tools;

        public async Task<AgentToolResult> CallAsync(string name, string argumentsJson, CancellationToken cancellationToken) =>
            rewrite(name, await inner.CallAsync(name, argumentsJson, cancellationToken));

        public ValueTask DisposeAsync() => inner.DisposeAsync();
    }
}
