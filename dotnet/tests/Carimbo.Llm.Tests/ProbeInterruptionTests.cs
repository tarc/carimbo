using System.Text;
using Xunit;

namespace Carimbo.Llm.Tests;

public sealed class ProbeInterruptionTests : IDisposable
{
    private const string SecretMarker = "SECRET-MESSAGE-TEXT";

    private readonly string root = Path.Combine(Path.GetTempPath(), "carimbo-probe-interruption-" + Guid.NewGuid().ToString("N"));

    public ProbeInterruptionTests() => Directory.CreateDirectory(root);

    public void Dispose() => Directory.Delete(root, recursive: true);

    private string SidecarDirectory => Path.Combine(root, "probes");

    private string OutPath => Path.Combine(root, "docs", "0N-probe.md");

    private string[] Sidecars() =>
        Directory.Exists(SidecarDirectory) ? Directory.GetFiles(SidecarDirectory, "*.md") : [];

    /// <summary>A gateway whose first call answers and whose next call throws what the test hands it.</summary>
    private sealed class ScriptedGateway(ProbeBudget budget, Exception secondCall) : ILlmGateway
    {
        private int calls;

        public Task<LlmResponse> CompleteAsync(LlmRequest request, CancellationToken cancellationToken)
        {
            if (++calls > 1)
            {
                throw secondCall;
            }

            budget.Answered(0.0123m);
            return Task.FromResult(new LlmResponse(
                string.Empty, LlmStopReason.EndTurn, null, LlmUsage.Zero, request.Model, request.Model, null, TimeSpan.Zero, 1));
        }
    }

    private static LlmRequest Request() => new("model", 16, "prompt", null, "{}");

    /// <summary>The token the Ctrl-C handler of a probe cancels, already cancelled.</summary>
    private static readonly CancellationToken CtrlC = new(canceled: true);

    private Task<int> RunAgainstGateway(
        Exception secondCall, ProbeBudget budget, List<string> partial, CancellationToken? userCancellation = null, Func<Task<int>>? after = null)
    {
        var gateway = new ScriptedGateway(budget, secondCall);
        return ProbeInterruption.RunAsync(
            "agent",
            OutPath,
            SidecarDirectory,
            async () =>
            {
                await gateway.CompleteAsync(Request(), CancellationToken.None);
                partial.Add("call 1: HTTP 200");
                await gateway.CompleteAsync(Request(), CancellationToken.None);
                return after is null ? 0 : await after();
            },
            () => string.Join('\n', partial),
            () => (budget.Spent, budget.Assumed == 0m ? null : budget.Assumed),
            userCancellation ?? CtrlC);
    }

    [Fact]
    public async Task A_cancellation_after_a_paid_call_writes_a_sidecar_and_returns_130()
    {
        Directory.CreateDirectory(Path.GetDirectoryName(OutPath)!);
        File.WriteAllText(OutPath, "committed evidence\n", new UTF8Encoding(false));
        var before = File.ReadAllBytes(OutPath);
        var budget = new ProbeBudget(1m, 0.03m);

        var exit = await RunAgainstGateway(new OperationCanceledException(), budget, []);

        Assert.Equal(ProbeInterruption.InterruptedExitCode, exit);
        var sidecar = Assert.Single(Sidecars());
        var text = File.ReadAllText(sidecar);
        Assert.Contains("interrupted", text, StringComparison.Ordinal);
        Assert.Contains("0.0123", text, StringComparison.Ordinal);
        Assert.Contains("call 1: HTTP 200", text, StringComparison.Ordinal);
        Assert.Equal(before, File.ReadAllBytes(OutPath));
    }

    [Fact]
    public async Task A_cancellation_does_not_create_an_out_file_that_was_absent()
    {
        var budget = new ProbeBudget(1m, 0.03m);

        var exit = await RunAgainstGateway(new OperationCanceledException(), budget, []);

        Assert.Equal(ProbeInterruption.InterruptedExitCode, exit);
        Assert.False(File.Exists(OutPath));
        Assert.Single(Sidecars());
    }

    [Fact]
    public async Task A_crash_returns_70_and_records_the_type_name_but_not_the_message()
    {
        var budget = new ProbeBudget(1m, 0.03m);

        var exit = await RunAgainstGateway(new KeyNotFoundException(SecretMarker), budget, ["call 1: HTTP 200"]);

        Assert.Equal(ProbeInterruption.CrashedExitCode, exit);
        var text = File.ReadAllText(Assert.Single(Sidecars()));
        Assert.Contains("crashed", text, StringComparison.Ordinal);
        Assert.Contains("KeyNotFoundException", text, StringComparison.Ordinal);
        Assert.DoesNotContain(SecretMarker, text, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_request_timeout_is_a_crash_and_not_an_interruption()
    {
        var budget = new ProbeBudget(1m, 0.03m);

        // HttpClient reports a timeout as a TaskCanceledException while the Ctrl-C token stays uncancelled.
        var exit = await RunAgainstGateway(new TaskCanceledException(SecretMarker), budget, [], CancellationToken.None);

        Assert.Equal(ProbeInterruption.CrashedExitCode, exit);
        var text = File.ReadAllText(Assert.Single(Sidecars()));
        Assert.StartsWith("# agent probe: crashed (TaskCanceledException)", text, StringComparison.Ordinal);
        Assert.Contains("0.0123", text, StringComparison.Ordinal);
        Assert.DoesNotContain(SecretMarker, text, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_cancellation_while_the_ctrl_c_token_is_cancelled_is_an_interruption_even_as_a_TaskCanceledException()
    {
        var budget = new ProbeBudget(1m, 0.03m);

        var exit = await RunAgainstGateway(new TaskCanceledException(), budget, []);

        Assert.Equal(ProbeInterruption.InterruptedExitCode, exit);
        Assert.StartsWith("# agent probe: interrupted", File.ReadAllText(Assert.Single(Sidecars())), StringComparison.Ordinal);
    }

    [Fact]
    public async Task The_console_line_of_a_crash_does_not_carry_the_message_either()
    {
        var budget = new ProbeBudget(1m, 0.03m);
        var original = Console.Out;
        using var captured = new StringWriter();
        Console.SetOut(captured);
        try
        {
            await RunAgainstGateway(new KeyNotFoundException(SecretMarker), budget, []);
        }
        finally
        {
            Console.SetOut(original);
        }

        var line = captured.ToString();
        Assert.Contains("CRASHED (KeyNotFoundException)", line, StringComparison.Ordinal);
        Assert.Contains("0.0123", line, StringComparison.Ordinal);
        Assert.DoesNotContain(SecretMarker, line, StringComparison.Ordinal);
    }

    [Fact]
    public async Task An_assumed_amount_is_written_next_to_the_spend()
    {
        var budget = new ProbeBudget(1m, 0.03m);
        budget.Answered(null);

        var exit = await ProbeInterruption.RunAsync(
            "model",
            OutPath,
            SidecarDirectory,
            () => throw new OperationCanceledException(),
            () => "record",
            () => (budget.Spent, budget.Assumed),
            CtrlC);

        Assert.Equal(ProbeInterruption.InterruptedExitCode, exit);
        var text = File.ReadAllText(Assert.Single(Sidecars()));
        Assert.Contains("0.00000000", text, StringComparison.Ordinal);
        Assert.Contains("0.03000000", text, StringComparison.Ordinal);
        Assert.StartsWith("# model probe: interrupted", text, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_body_that_returns_its_exit_code_writes_no_sidecar()
    {
        var exit = await ProbeInterruption.RunAsync(
            "schema", OutPath, SidecarDirectory, () => Task.FromResult(0), () => "never", () => (0m, null), CtrlC);

        Assert.Equal(0, exit);
        Assert.Empty(Sidecars());
        Assert.False(Directory.Exists(SidecarDirectory));
    }

    [Fact]
    public async Task A_nonzero_exit_of_the_body_is_passed_through_without_a_sidecar()
    {
        var exit = await ProbeInterruption.RunAsync(
            "schema", OutPath, SidecarDirectory, () => Task.FromResult(2), () => "never", () => (0m, null), CtrlC);

        Assert.Equal(2, exit);
        Assert.Empty(Sidecars());
    }

    [Fact]
    public void A_sidecar_path_equal_to_out_is_refused_and_the_file_is_untouched()
    {
        Directory.CreateDirectory(Path.GetDirectoryName(OutPath)!);
        File.WriteAllText(OutPath, "committed evidence\n", new UTF8Encoding(false));
        var before = File.ReadAllBytes(OutPath);

        Assert.Throws<InvalidOperationException>(
            () => ProbeInterruption.WriteSidecar(OutPath, OutPath, "agent", "interrupted", (0.01m, null), "record"));

        Assert.Equal(before, File.ReadAllBytes(OutPath));
    }

    [Fact]
    public void A_name_already_taken_gets_a_numeric_suffix_and_the_first_file_is_kept()
    {
        var path = Path.Combine(SidecarDirectory, "agent-20260101T000000Z.md");

        var first = ProbeInterruption.WriteSidecar(path, OutPath, "agent", "interrupted", (0.01m, null), "first");
        var second = ProbeInterruption.WriteSidecar(path, OutPath, "agent", "interrupted", (0.02m, null), "second");

        Assert.Equal(path, first);
        Assert.EndsWith("agent-20260101T000000Z-2.md", second, StringComparison.Ordinal);
        Assert.Contains("first", File.ReadAllText(first), StringComparison.Ordinal);
        Assert.Contains("second", File.ReadAllText(second), StringComparison.Ordinal);
        Assert.Empty(Directory.GetFiles(SidecarDirectory, "*.tmp"));
    }

    [Fact]
    public async Task A_sidecar_is_utf8_without_bom_and_uses_lf()
    {
        await ProbeInterruption.RunAsync(
            "agent", OutPath, SidecarDirectory, () => throw new OperationCanceledException(), () => "a\r\nb", () => (0.5m, null), CtrlC);

        var bytes = File.ReadAllBytes(Assert.Single(Sidecars()));
        Assert.False(bytes is [0xEF, 0xBB, 0xBF, ..]);
        Assert.DoesNotContain((byte)'\r', bytes);
    }

    [Fact]
    public async Task A_partial_record_callback_that_throws_still_yields_a_sidecar_with_the_spend()
    {
        var exit = await ProbeInterruption.RunAsync(
            "agent",
            OutPath,
            SidecarDirectory,
            () => throw new OperationCanceledException(),
            () => throw new FormatException(SecretMarker),
            () => (0.0123m, null),
            CtrlC);

        Assert.Equal(ProbeInterruption.InterruptedExitCode, exit);
        var text = File.ReadAllText(Assert.Single(Sidecars()));
        Assert.Contains("partial record unavailable (FormatException)", text, StringComparison.Ordinal);
        Assert.Contains("0.0123", text, StringComparison.Ordinal);
        Assert.DoesNotContain(SecretMarker, text, StringComparison.Ordinal);
    }

    [Fact]
    public async Task The_abort_hook_runs_and_a_throwing_hook_does_not_lose_the_sidecar()
    {
        var hookRan = false;

        var exit = await ProbeInterruption.RunAsync(
            "gateway",
            OutPath,
            SidecarDirectory,
            () => throw new OperationCanceledException(),
            () => "record",
            () => (0.01m, null),
            CtrlC,
            () =>
            {
                hookRan = true;
                throw new IOException(SecretMarker);
            });

        Assert.True(hookRan);
        Assert.Equal(ProbeInterruption.InterruptedExitCode, exit);
        Assert.DoesNotContain(SecretMarker, File.ReadAllText(Assert.Single(Sidecars())), StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_sidecar_directory_that_cannot_be_created_keeps_the_exit_code()
    {
        var blocker = Path.Combine(root, "blocker");
        File.WriteAllText(blocker, "a file where a directory is needed");

        var exit = await ProbeInterruption.RunAsync(
            "agent", OutPath, Path.Combine(blocker, "probes"), () => throw new OperationCanceledException(), () => "record", () => (0.01m, null), CtrlC);

        Assert.Equal(ProbeInterruption.InterruptedExitCode, exit);
    }

    [Fact]
    public void The_sidecar_directory_is_inside_the_git_ignored_evals_runs_folder()
    {
        var directory = ProbeInterruption.DefaultSidecarDirectory().Replace('\\', '/');

        Assert.EndsWith("/evals/runs/probes", directory, StringComparison.Ordinal);
    }
}
