using System.Text.Json;
using Carimbo.Domain;
using Carimbo.Llm;

namespace Carimbo.Tests.Shared;

/// <summary>The scripted-model fixtures of the Agent and Api tests: tool calls, answers and the approving decision.</summary>
internal static partial class Scripts
{
    public static readonly LlmUsage Usage = new(1000, 200, 0, 0, 0);

    public static LlmToolCall Call(int number, string name, string caseId) =>
        new($"toolu_{number:00}", name, name == "get_policy" ? "{}" : "{\"case_id\":\"" + caseId + "\"}");

    /// <summary>The four calls a thorough model makes on its first turn.</summary>
    public static IReadOnlyList<LlmToolCall> FourCalls(string caseId) =>
    [
        Call(1, "get_extraction_status", caseId),
        Call(2, "get_invoice", caseId),
        Call(3, "get_validator_findings", caseId),
        Call(4, "get_policy", caseId),
    ];

    public static LlmResponse ToolUse(LlmRequest request, params LlmToolCall[] calls) =>
        new(
            string.Empty,
            LlmStopReason.ToolUse,
            null,
            Usage,
            request.Model,
            request.Model,
            "msg_tool",
            TimeSpan.FromMilliseconds(40),
            1)
        {
            Blocks = [.. calls.Select(LlmContentBlock.OfToolUse)],
        };

    public static LlmResponse Answer(LlmRequest request, Decision decision) => Answer(request, Json(decision));

    public static LlmResponse Answer(LlmRequest request, string text, LlmStopReason stop = LlmStopReason.EndTurn, string? detail = null) =>
        new(text, stop, detail, Usage, request.Model, request.Model, "msg_answer", TimeSpan.FromMilliseconds(30), 1)
        {
            Blocks = text.Length == 0 ? [] : [LlmContentBlock.OfText(text)],
        };

    public static Decision Approve() => new(
        [
            new EvidenceItem("get_invoice", "recipient.tax_id", "CARIMBO0000177"),
            new EvidenceItem("get_policy", "buyer_cnpj", "CARIMBO0000177"),
        ],
        "The recipient is the buyer and no rule matches.",
        DecisionOutcome.Approve,
        DecisionCause.None);

    public static Decision Of(DecisionOutcome outcome, DecisionCause cause) =>
        new([], "Scripted decision.", outcome, cause);

    public static string Json(Decision decision) => JsonSerializer.Serialize(decision, Wire.Options);
}
