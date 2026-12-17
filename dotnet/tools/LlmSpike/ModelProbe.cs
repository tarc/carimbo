// Phase 6 model probe (plan 06-10, decisions D-04 and D-06 step 1). Reached through `LlmSpike --model-probe`; never
// part of `dotnet test`.
//
// It sends the real first extraction request (prompt extract-003, the committed model-facing schema, the case PDF,
// MaxTokens 16000, no follow-ups, no response cache) to claude-haiku-5-5 through AnthropicLlmGateway wrapped in
// CostAccountingLlmGateway, over eight planned calls:
//
//   nfe-0002 at effort unset, low, medium, high; nfe-0094 at medium; nfe-0038 at low, medium, high
//
// --dry-run answers every request from a recording handler (no key, no network) and prints what each planned request
// carries. The live run is reached only through `just model-probe` and is capped by --budget-usd, with a fixed
// reserve checked before every call.
//
// Secrets: the key comes from the environment, is passed explicitly and is never printed. The record holds shapes,
// counts, status codes and parse outcomes only: no key, header, request body, PDF bytes or model text.
using System.Globalization;
using System.Net;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Carimbo.Domain;
using Carimbo.Extraction;
using Carimbo.Llm;

internal static class ModelProbe
{
    internal const string Model = "claude-haiku-5-5";
    internal const int MaxTokens = 16000;

    /// <summary>The spend that must still fit in the budget before a call is sent.</summary>
    internal const decimal CallReserveUsd = 0.03m;

    /// <summary>The eight planned calls in order. A null effort sends no <c>output_config.effort</c>.</summary>
    internal static readonly IReadOnlyList<PlannedCall> Plan =
    [
        new("nfe-0002", null),
        new("nfe-0002", LlmEffort.Low),
        new("nfe-0002", LlmEffort.Medium),
        new("nfe-0002", LlmEffort.High),
        new("nfe-0094", LlmEffort.Medium),
        new("nfe-0038", LlmEffort.Low),
        new("nfe-0038", LlmEffort.Medium),
        new("nfe-0038", LlmEffort.High),
    ];

    public static async Task<int> RunAsync(string[] args, bool dryRun)
    {
        string? Arg(string name)
        {
            var i = Array.IndexOf(args, name);
            return i >= 0 && i + 1 < args.Length ? args[i + 1] : null;
        }

        var cases = Arg("--cases");
        var budgetText = Arg("--budget-usd");
        var outPath = Arg("--out");
        decimal budget = 0m;
        var budgetOk = budgetText is not null
            && decimal.TryParse(budgetText, NumberStyles.AllowDecimalPoint, CultureInfo.InvariantCulture, out budget);
        if (cases is null || (!dryRun && (!budgetOk || outPath is null)))
        {
            Console.Error.WriteLine("usage: LlmSpike --model-probe [--dry-run] --budget-usd DECIMAL --cases PATH --out PATH");
            return 64;
        }

        if (!Directory.Exists(cases))
        {
            Console.Error.WriteLine($"{cases} not found");
            return 66;
        }

        var pdfs = new Dictionary<string, byte[]>(StringComparer.Ordinal);
        foreach (var name in Plan.Select(p => p.Case).Distinct(StringComparer.Ordinal))
        {
            var path = Path.Combine(cases, name + ".pdf");
            if (File.Exists(path))
            {
                pdfs[name] = File.ReadAllBytes(path);
            }
            else if (dryRun)
            {
                pdfs[name] = Encoding.ASCII.GetBytes("%PDF-1.4 dry-run stand-in");
            }
            else
            {
                Console.Error.WriteLine($"{path} not found");
                return 66;
            }
        }

        if (dryRun)
        {
            return await DryRunAsync(pdfs);
        }

        // D-10: the dedicated project variable first, then the standard one.
        var key = Environment.GetEnvironmentVariable("CARIMBO_ANTHROPIC_API_KEY");
        if (string.IsNullOrWhiteSpace(key))
        {
            key = Environment.GetEnvironmentVariable("ANTHROPIC_API_KEY");
        }

        if (string.IsNullOrWhiteSpace(key))
        {
            Console.Error.WriteLine("provider key unset");
            return 2;
        }

        using var cancellation = new CancellationTokenSource();
        Console.CancelKeyPress += (_, e) =>
        {
            e.Cancel = true;
            cancellation.Cancel();
        };

        string sidecarDirectory;
        try
        {
            sidecarDirectory = ProbeInterruption.DefaultSidecarDirectory();
        }
        catch (InvalidOperationException ex)
        {
            Console.Error.WriteLine(ex.Message);
            return 2;
        }

        var run = new Run(key, budget, pdfs, cancellation.Token);

        // D-07, IN-03: on Ctrl-C or a crash the calls, spend and assumed amount so far go to a git-ignored sidecar, never over --out.
        return await ProbeInterruption.RunAsync(
            "model",
            outPath!,
            sidecarDirectory,
            async () =>
            {
                var text = await run.ExecuteAsync();
                var full = Path.GetFullPath(outPath!);
                Directory.CreateDirectory(Path.GetDirectoryName(full)!);
                File.WriteAllText(full + ".tmp", text, new UTF8Encoding(false));
                File.Move(full + ".tmp", full, overwrite: true);
                Console.WriteLine($"PROBE DONE: spend {Run.Money(run.Spent)} plus assumed {Run.Money(run.Assumed)} of {Run.Money(budget)}; wrote {outPath}");
                return 0;
            },
            run.PartialRecord,
            () => (run.Spent, run.Assumed),
            cancellation.Token);
    }

    /// <summary>The real first extraction request for one planned call.</summary>
    internal static LlmRequest BuildRequest(PlannedCall call, byte[] pdf)
    {
        var contract = ExtractionContract.Default;
        return new LlmRequest(
            Model, MaxTokens, contract.Prompt, new LlmDocument("application/pdf", pdf), contract.OutputSchemaJson)
        {
            CacheDocument = false,
            PromptVersion = contract.PromptVersion,
            Effort = call.Effort,
        };
    }

    internal static string EffortName(LlmEffort? effort) => effort is { } e ? LlmEfforts.ToWire(e) : "unset";

    /// <summary>No key, no network: each planned request is built the way the run builds it and recorded, then answered 400.</summary>
    private static async Task<int> DryRunAsync(IReadOnlyDictionary<string, byte[]> pdfs)
    {
        var contract = ExtractionContract.Default;
        Console.WriteLine($"model {Model}, prompt {contract.PromptVersion}, max_tokens {MaxTokens}, no response cache");
        Console.WriteLine($"model-facing schema sha256 {contract.OutputSchemaSha256}, {Encoding.UTF8.GetByteCount(contract.OutputSchemaJson)} bytes");

        var number = 0;
        foreach (var call in Plan)
        {
            number++;
            var handler = new RecordingHandler((HttpStatusCode.BadRequest, "{}"));
            using var gateway = new AnthropicLlmGateway(
                new AnthropicLlmGatewayOptions("dry-run-key", new Uri("http://anthropic.invalid"), TimeSpan.FromSeconds(30), 0), handler);
            try
            {
                await gateway.CompleteAsync(BuildRequest(call, pdfs[call.Case]), CancellationToken.None);
            }
            catch (LlmGatewayException)
            {
                // The canned answer is a 400 on purpose: only the recorded request matters here.
            }

            var output = JsonNode.Parse(handler.RequestBodies[0])!["output_config"];
            var format = output?["format"] is not null;
            var effort = output?["effort"]?.GetValue<string>();
            Console.WriteLine(
                $"planned call {number}: case {call.Case}, effort {EffortName(call.Effort)}: "
                + $"output_config.format {(format ? "yes" : "no")}, "
                + $"output_config.effort {(effort is null ? "absent" : effort)}");
        }

        return 0;
    }

    internal sealed record PlannedCall(string Case, LlmEffort? Effort);

    private sealed record CallRecord(
        PlannedCall Call,
        string Outcome,
        int? HttpStatus,
        bool Accepted,
        bool Rejected,
        LlmResponse? Response,
        bool Valid,
        decimal Cost,
        string? SkipNote);

    private sealed class Run(string key, decimal budget, IReadOnlyDictionary<string, byte[]> pdfs, CancellationToken ct)
    {
        private readonly LlmPricingTable pricing = LlmPricingTable.LoadEmbedded();
        private readonly ExtractionContract contract = ExtractionContract.Default;
        private readonly List<CallRecord> records = [];
        private readonly ProbeBudget ledger = new(budget, CallReserveUsd);

        public decimal Spent => ledger.Spent;

        public decimal Assumed => ledger.Assumed;

        public static string Money(decimal value) => "US$" + value.ToString("F4", CultureInfo.InvariantCulture);

        /// <summary>
        /// The calls recorded so far, for an interrupted or crashed run (D-07): case, effort, outcome, stop reason, token
        /// counts, validity and cost per call. No key, request body, PDF bytes or model text.
        /// </summary>
        public string PartialRecord()
        {
            var partial = new StringBuilder();
            partial.AppendLine("## Calls so far");
            partial.AppendLine();
            partial.AppendLine("| # | Case | Effort | Outcome | Stop | Input | Output | Schema-valid | Cost |");
            partial.AppendLine("|---|------|--------|---------|------|-------|--------|--------------|------|");
            var n = 0;
            foreach (var r in records.ToArray())
            {
                n++;
                var stop = r.Response is { } resp ? resp.StopReason.ToString() : "-";
                var input = r.Response is { } a ? a.Usage.InputTokens.ToString(CultureInfo.InvariantCulture) : "-";
                var output = r.Response is { } b ? b.Usage.OutputTokens.ToString(CultureInfo.InvariantCulture) : "-";
                partial.AppendLine(
                    $"| {n} | {r.Call.Case} | {EffortName(r.Call.Effort)} | {r.Outcome} | {stop} | {input} | {output} | {Yes(r.Valid)} | {Money(r.Cost)} |");
            }

            return partial.ToString();
        }

        public async Task<string> ExecuteAsync()
        {
            using var inner = new AnthropicLlmGateway(
                new AnthropicLlmGatewayOptions(key, null, TimeSpan.FromSeconds(300), 0));
            var gateway = new CostAccountingLlmGateway(inner, pricing);

            var number = 0;
            foreach (var call in Plan)
            {
                number++;
                var label = $"call {number} ({call.Case}, effort {EffortName(call.Effort)})";
                if (!ledger.CanSend)
                {
                    records.Add(new CallRecord(call, "skipped: budget", null, false, false, null, false, 0m, "budget"));
                    Console.WriteLine($"  skipped {label}");
                    continue;
                }

                Console.WriteLine($"  {label}");
                records.Add(await SendAsync(gateway, call));
            }

            return Render();
        }

        private async Task<CallRecord> SendAsync(CostAccountingLlmGateway gateway, PlannedCall call)
        {
            try
            {
                var response = await gateway.CompleteAsync(BuildRequest(call, pdfs[call.Case]), ct);
                var priced = response.Cost?.AmountUsd;
                ledger.Answered(priced);
                var valid = response.StopReason == LlmStopReason.EndTurn && ParsesClean(response.Text);
                return new CallRecord(
                    call, priced is null ? "HTTP 200 (unpriced)" : "HTTP 200", 200, true, false, response, valid, priced ?? 0m, null);
            }
            catch (LlmGatewayException ex)
            {
                ledger.Failed(ex.HttpStatus, ex.HttpAttempts);
                var status = ex.HttpStatus?.ToString(CultureInfo.InvariantCulture) ?? "none";
                return new CallRecord(
                    call, $"failed: {ex.Kind}, HTTP {status}", ex.HttpStatus, false, ex.HttpStatus == 400, null, false, 0m, null);
            }
        }

        private static bool ParsesClean(string text)
        {
            try
            {
                var invoice = JsonSerializer.Deserialize<Invoice>(text, Wire.Options);
                return invoice is not null && invoice.PatternViolations().Count == 0 && invoice.NullViolations().Count == 0;
            }
            catch (JsonException)
            {
                return false;
            }
        }

        private static string Yes(bool value) => value ? "yes" : "no";

        private IEnumerable<CallRecord> At(string caseName, LlmEffort? effort) =>
            records.Where(r => r.Call.Case == caseName && r.Call.Effort == effort);

        /// <summary>An effort level counts as accepted when at least one call at it returned and none was answered 400.</summary>
        private bool EffortAccepted(LlmEffort effort)
        {
            var calls = records.Where(r => r.Call.Effort == effort).ToList();
            return calls.Any(r => r.Accepted) && !calls.Any(r => r.Rejected);
        }

        private bool MediumPasses(string caseName) =>
            At(caseName, LlmEffort.Medium).Any(r => r.Accepted && r.Valid);

        private string Render()
        {
            var doc = new StringBuilder();
            doc.AppendLine("# Phase 6 model probe: claude-haiku-5-5 on PDF plus structured output");
            doc.AppendLine();
            doc.AppendLine("Recorded by `dotnet/tools/LlmSpike --model-probe` against the live Anthropic API (plan 06-10, D-04, D-06 step 1).");
            doc.AppendLine("This record is sanitised: it holds shapes, counts, status codes and parse outcomes only. It contains no provider key,");
            doc.AppendLine("no request header, no request body, no PDF bytes and no model text.");
            doc.AppendLine();

            doc.AppendLine("## Setup");
            doc.AppendLine();
            doc.AppendLine($"- Run date (UTC): {DateTime.UtcNow:yyyy-MM-dd}");
            doc.AppendLine($"- Model: `{Model}`");
            doc.AppendLine("- Cases: nfe-0002 (text layer, 1 item, 1 page), nfe-0094 (image-only, blur mild, 3 items), nfe-0038 (text layer, 80 items, 2 pages, the longest output)");
            doc.AppendLine("- Efforts: nfe-0002 at unset, low, medium, high; nfe-0094 at medium; nfe-0038 at low, medium, high");
            doc.AppendLine($"- Max tokens: {MaxTokens}");
            doc.AppendLine($"- Prompt: `{contract.PromptVersion}`; model-facing schema sha256 `{contract.OutputSchemaSha256}` ({Encoding.UTF8.GetByteCount(contract.OutputSchemaJson)} bytes)");
            doc.AppendLine("- Each call is the first extraction request: no follow-up turns, no document cache breakpoint, no response cache, no HTTP retries");
            doc.AppendLine($"- Probe budget: {Money(budget)}; a call is skipped when the spend so far, the assumed reserve and {Money(CallReserveUsd)} would pass the budget");
            doc.AppendLine();

            doc.AppendLine("## Result");
            doc.AppendLine();
            doc.AppendLine("| # | Case | Effort | Outcome | Stop | Input | Cache read | Cache write | Output | Thinking | Redacted | Schema-valid | Cost | Latency | Model returned |");
            doc.AppendLine("|---|------|--------|---------|------|-------|------------|-------------|--------|----------|----------|--------------|------|---------|----------------|");
            var n = 0;
            foreach (var r in records)
            {
                n++;
                if (r.Response is { } resp)
                {
                    var u = resp.Usage;
                    var thinking = resp.Blocks.Count(b => b.Kind == LlmContentKind.Thinking);
                    var redacted = resp.Blocks.Count(b => b.Kind == LlmContentKind.RedactedThinking);
                    doc.AppendLine(
                        $"| {n} | {r.Call.Case} | {EffortName(r.Call.Effort)} | {r.Outcome} | {resp.StopReason} | {u.InputTokens} | {u.CacheReadTokens} "
                        + $"| {u.CacheWrite5mTokens + u.CacheWrite1hTokens} | {u.OutputTokens} | {thinking} | {redacted} | {Yes(r.Valid)} "
                        + $"| {Money(r.Cost)} | {resp.Latency.TotalSeconds:F1}s | {resp.ModelReturned ?? "none"} |");
                }
                else
                {
                    doc.AppendLine(
                        $"| {n} | {r.Call.Case} | {EffortName(r.Call.Effort)} | {r.Outcome} | - | - | - | - | - | - | - | no | {Money(0m)} | - | - |");
                }
            }

            doc.AppendLine();
            var pass = MediumPasses("nfe-0002") && MediumPasses("nfe-0094")
                && EffortAccepted(LlmEffort.Low) && EffortAccepted(LlmEffort.Medium) && EffortAccepted(LlmEffort.High);
            doc.AppendLine($"**Verdict:** {(pass ? "PASS" : "FAIL")}");
            doc.AppendLine();
            doc.AppendLine("PASS means the medium-effort calls on nfe-0002 and nfe-0094 returned HTTP 200, stop reason end_turn and a schema-valid invoice, "
                + "and low, medium and high were each accepted without a 400.");
            doc.AppendLine($"- medium on nfe-0002: {Yes(MediumPasses("nfe-0002"))}; medium on nfe-0094: {Yes(MediumPasses("nfe-0094"))}");
            doc.AppendLine($"- accepted without a 400: low {Yes(EffortAccepted(LlmEffort.Low))}, medium {Yes(EffortAccepted(LlmEffort.Medium))}, high {Yes(EffortAccepted(LlmEffort.High))}");
            doc.AppendLine();

            RenderFindings(doc);
            RenderSpend(doc);
            return doc.ToString();
        }

        private void RenderFindings(StringBuilder doc)
        {
            doc.AppendLine("## Findings");
            doc.AppendLine();

            var unset = At("nfe-0002", null).FirstOrDefault(r => r.Response is not null)?.Response;
            if (unset is null)
            {
                doc.AppendLine("- Thinking at the default effort (effort unset, nfe-0002): not determined, the call did not return.");
            }
            else
            {
                var thinking = unset.Blocks.Count(b => b.Kind == LlmContentKind.Thinking);
                var redacted = unset.Blocks.Count(b => b.Kind == LlmContentKind.RedactedThinking);
                doc.AppendLine($"- Thinking at the default effort (effort unset, nfe-0002): {thinking} thinking and {redacted} redacted-thinking blocks, {unset.Usage.OutputTokens} output tokens.");
            }

            var outputs = records
                .Where(r => r.Response is not null)
                .GroupBy(r => r.Call.Case)
                .Select(g => $"{g.Key}: " + string.Join(", ", g.Select(r => $"{EffortName(r.Call.Effort)} {r.Response!.Usage.OutputTokens}")));
            var outputLine = string.Join("; ", outputs);
            doc.AppendLine($"- Output tokens per effort ({(outputLine.Length == 0 ? "no call returned" : outputLine)}).");

            var longest = records.Where(r => r.Call.Case == "nfe-0038").ToList();
            if (!longest.Any(r => r.Response is not null))
            {
                doc.AppendLine("- Truncation on nfe-0038 (80 items): not determined, no call returned.");
            }
            else
            {
                var truncated = longest.Where(r => r.Response?.StopReason == LlmStopReason.MaxTokens)
                    .Select(r => EffortName(r.Call.Effort)).ToList();
                doc.AppendLine(truncated.Count == 0
                    ? $"- Truncation on nfe-0038 (80 items): no call hit max_tokens {MaxTokens}."
                    : $"- Truncation on nfe-0038 (80 items): max_tokens {MaxTokens} was hit at effort {string.Join(", ", truncated)}.");
            }

            var unpriced = records.Where(r => r.Response is not null).Count(r => r.Response!.Cost?.AmountUsd is null);
            doc.AppendLine($"- Pricing used `{Model}` from pricing.json (version `{pricing.Version}`): every returned call priced: {Yes(unpriced == 0 && pricing.CanPrice(Model))}.");
            doc.AppendLine();
        }

        private void RenderSpend(StringBuilder doc)
        {
            doc.AppendLine("## Spend");
            doc.AppendLine();
            doc.AppendLine($"- Total: {Money(Spent)}");
            doc.AppendLine($"- Assumed (a {Money(CallReserveUsd)} reserve for each call that may have been billed without a known cost): {Money(Assumed)}");
            doc.AppendLine($"- Budget: {Money(budget)}; within budget: {ledger.Within} (total plus assumed {Money(ledger.Committed)})");
            doc.AppendLine($"- Calls sent: {records.Count(r => r.SkipNote is null)} of {records.Count}");
        }
    }
}
