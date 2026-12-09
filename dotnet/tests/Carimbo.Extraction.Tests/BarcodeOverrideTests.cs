using System.Text.Json;
using System.Text.Json.Nodes;
using Carimbo.Domain;
using Carimbo.Extraction.Barcode;
using Carimbo.GroundTruth;
using Carimbo.Llm;
using Carimbo.Validation;
using Xunit;

namespace Carimbo.Extraction.Tests;

/// <summary>
/// The barcode key replacing the model's access key inside the extractor (DECISIONS D-64, DGEN-01): the tracer over a
/// committed dev DANFE, then the substitution edge cases, the switch, the repair cross-check and cache identity.
/// </summary>
public class BarcodeOverrideTests
{
    private const string ModelName = "model-under-test";

    private static readonly ExtractionContext Context = new(new DateOnly(2026, 10, 1));

    private static readonly ExtractionSettings Settings = new() { Model = ModelName, MaxTokens = 1234, MaxRepairs = 2 };

    [Fact]
    public async Task A_transposed_model_key_on_a_readable_dev_pdf_is_replaced_by_the_barcode_key()
    {
        var pdf = TestRepo.ReadBytes("data", "dataset", "nfe-0002.pdf");
        var invoice = NfeXmlMapper.Load(TestRepo.Path("data", "dataset", "nfe-0002.xml"));
        var swapped = Transpose(invoice.AccessKey);
        var text = AnswerFor(invoice, o => o["access_key"] = swapped);
        var gateway = new ScriptedGateway(text);

        var extractor = new InvoiceExtractor(
            gateway,
            ExtractionContract.Default,
            Settings,
            new InvoiceValidator(new ValidationOptions()),
            new PdfiumZxingKeyReader());
        var result = await extractor.ExtractAsync(pdf, Context, TestContext.Current.CancellationToken);

        var success = Assert.IsType<ExtractionOutcome.Success>(result.Outcome);
        Assert.Equal(invoice.AccessKey, success.Invoice.AccessKey);
        Assert.NotEqual(swapped, invoice.AccessKey);
        Assert.NotNull(result.Key);
        Assert.Equal(KeySources.BarcodeCorrected, result.Key.KeySource);
        Assert.Equal(swapped, result.Key.ModelAccessKey);
        Assert.Equal(BarcodeKeyStatus.Decoded, result.Key.Barcode.Status);
        Assert.Equal(invoice.AccessKey, result.Key.Barcode.AccessKey);
        Assert.Equal(220, result.Key.Barcode.Dpi);
        Assert.Equal(text, result.RawOutput);
        Assert.Single(gateway.Requests);
        Assert.True(result.AccessKeyBarcode);
    }


    // ---------------------------------------------------------------- substitution edge cases (Task 3)

    [Fact]
    public async Task A_model_key_equal_to_the_barcode_key_is_barcode_agreed()
    {
        var result = await ExtractWithFakeAsync(Decoded(), ValidJson());

        Assert.IsType<ExtractionOutcome.Success>(result.Outcome);
        Assert.Equal(KeySources.BarcodeAgreed, result.Key!.KeySource);
        Assert.Equal(ValidKey, result.Key.ModelAccessKey);
        Assert.Equal(BarcodeKeyStatus.Decoded, result.Key.Barcode.Status);
    }

    [Fact]
    public async Task A_model_key_with_one_digit_changed_is_corrected_and_the_answer_succeeds()
    {
        var wrong = ValidKey[..43] + ((ValidKey[43] - '0' + 1) % 10);

        var result = await ExtractWithFakeAsync(Decoded(), ValidJson(o => o["access_key"] = wrong));

        var success = Assert.IsType<ExtractionOutcome.Success>(result.Outcome);
        Assert.Equal(ValidKey, success.Invoice.AccessKey);
        Assert.Equal(KeySources.BarcodeCorrected, result.Key!.KeySource);
        Assert.Equal(wrong, result.Key.ModelAccessKey);
    }

    [Fact]
    public async Task A_43_character_model_key_succeeds_because_the_key_is_substituted_before_strict_parsing()
    {
        var short43 = ValidKey[..43];

        var result = await ExtractWithFakeAsync(Decoded(), ValidJson(o => o["access_key"] = short43));

        var success = Assert.IsType<ExtractionOutcome.Success>(result.Outcome);
        Assert.Equal(ValidKey, success.Invoice.AccessKey);
        Assert.Equal(KeySources.BarcodeCorrected, result.Key!.KeySource);
        Assert.Equal(short43, result.Key.ModelAccessKey);
    }

    [Fact]
    public async Task An_answer_without_an_access_key_member_succeeds_when_the_barcode_decodes()
    {
        var result = await ExtractWithFakeAsync(Decoded(), ValidJson(o => o.Remove("access_key")));

        var success = Assert.IsType<ExtractionOutcome.Success>(result.Outcome);
        Assert.Equal(ValidKey, success.Invoice.AccessKey);
        Assert.Equal(KeySources.BarcodeCorrected, result.Key!.KeySource);
        Assert.Null(result.Key.ModelAccessKey);
    }

    [Theory]
    [InlineData("[1, 2, 3]")]
    [InlineData("this is not json")]
    [InlineData("null")]
    public async Task An_answer_that_is_not_a_json_object_is_schema_invalid_as_without_a_reader(string text)
    {
        var without = await ExtractWithAsync(null, text);
        var with = await ExtractWithFakeAsync(Decoded(), text);

        var expected = Assert.IsType<ExtractionOutcome.SchemaInvalid>(without.Outcome);
        var actual = Assert.IsType<ExtractionOutcome.SchemaInvalid>(with.Outcome);
        Assert.Equal(expected.Error, actual.Error);
        Assert.Equal(text, with.RawOutput);
        Assert.NotNull(with.Key);
        Assert.Null(with.Key.KeySource);
        Assert.Null(with.Key.ModelAccessKey);
        Assert.Equal(BarcodeKeyStatus.Decoded, with.Key.Barcode.Status);
    }

    [Fact]
    public async Task An_unreadable_barcode_leaves_the_model_key_in_place_with_the_reason_recorded()
    {
        var unreadable = BarcodeKeyResult.Unreadable(BarcodeReasons.NoSymbol);
        var swapped = Transpose(ValidKey);

        var result = await ExtractWithFakeAsync(unreadable, ValidJson(o => o["access_key"] = ValidKey));

        Assert.IsType<ExtractionOutcome.Success>(result.Outcome);
        Assert.Equal(KeySources.ModelFallback, result.Key!.KeySource);
        Assert.Equal(ValidKey, result.Key.ModelAccessKey);
        Assert.Equal(BarcodeReasons.NoSymbol, result.Key.Barcode.Reason);

        var broken = await ExtractWithFakeAsync(unreadable, ValidJson(o => o["access_key"] = swapped));
        Assert.Equal(KeySources.ModelFallback, broken.Key!.KeySource);
        Assert.Equal(swapped, broken.Key.ModelAccessKey);
        Assert.IsNotType<ExtractionOutcome.Success>(broken.Outcome);
    }

    [Fact]
    public async Task An_unreadable_barcode_does_not_rescue_a_43_character_key()
    {
        var result = await ExtractWithFakeAsync(
            BarcodeKeyResult.Unreadable(BarcodeReasons.InvalidKey),
            ValidJson(o => o["access_key"] = ValidKey[..43]));

        Assert.IsType<ExtractionOutcome.SchemaInvalid>(result.Outcome);
        Assert.Equal(KeySources.ModelFallback, result.Key!.KeySource);
    }

    [Theory]
    [InlineData(LlmStopReason.Refusal)]
    [InlineData(LlmStopReason.MaxTokens)]
    public async Task A_refused_or_truncated_answer_records_the_barcode_and_parses_nothing(LlmStopReason stopReason)
    {
        var reader = new FakeReader(Decoded());
        var gateway = new ScriptedGateway(stopReason, ValidJson());
        var extractor = Extractor(gateway, reader, Settings);

        var result = await extractor.ExtractAsync(Pdf, Context, TestContext.Current.CancellationToken);

        Assert.IsNotType<ExtractionOutcome.Success>(result.Outcome);
        Assert.NotNull(result.Key);
        Assert.Null(result.Key.KeySource);
        Assert.Null(result.Key.ModelAccessKey);
        Assert.Equal(BarcodeKeyStatus.Decoded, result.Key.Barcode.Status);
        Assert.True(result.AccessKeyBarcode);
    }

    [Fact]
    public async Task An_infrastructure_failure_records_the_barcode_without_a_key_source()
    {
        var reader = new FakeReader(Decoded());
        var extractor = Extractor(new FailingGateway(), reader, Settings);

        var result = await extractor.ExtractAsync(Pdf, Context, TestContext.Current.CancellationToken);

        Assert.IsType<ExtractionOutcome.InfrastructureFailure>(result.Outcome);
        Assert.Null(result.Key!.KeySource);
        Assert.Equal(BarcodeKeyStatus.Decoded, result.Key.Barcode.Status);
    }

    [Fact]
    public async Task A_duplicate_access_key_member_never_raises_out_of_the_extractor()
    {
        var text = ValidJson().Insert(1, "\"access_key\":\"" + new string('1', 44) + "\",");

        var result = await ExtractWithFakeAsync(Decoded(), text);

        Assert.IsType<ExtractionOutcome.SchemaInvalid>(result.Outcome);
        Assert.Equal(text, result.RawOutput);
    }

    [Fact]
    public async Task With_repairs_the_barcode_is_read_once_for_all_three_attempts()
    {
        var reader = new FakeReader(Decoded());
        var wrongTotal = ValidJson(o => SetTotal(o, "156.00"));
        var gateway = new ScriptedGateway(wrongTotal, wrongTotal, ValidJson());
        var extractor = Extractor(gateway, reader, Settings);

        var result = await extractor.ExtractAsync(Pdf, Context, TestContext.Current.CancellationToken);

        Assert.Equal(3, result.Attempts.Count);
        Assert.Equal(1, reader.Calls);
        Assert.IsType<ExtractionOutcome.Success>(result.Outcome);
        Assert.All(result.Attempts, attempt => Assert.NotNull(attempt.Key));
    }

    [Fact]
    public async Task Raw_output_and_the_follow_up_assistant_turns_are_the_model_text_byte_for_byte()
    {
        var wrongTotal = ValidJson(o =>
        {
            SetTotal(o, "156.00");
            o["access_key"] = Transpose(ValidKey);
        });
        var gateway = new ScriptedGateway(wrongTotal, wrongTotal, ValidJson());
        var extractor = Extractor(gateway, new FakeReader(Decoded()), Settings);

        var result = await extractor.ExtractAsync(Pdf, Context, TestContext.Current.CancellationToken);

        Assert.Equal(3, gateway.Requests.Count);
        Assert.Equal(wrongTotal, result.Attempts[0].RawOutput);
        Assert.Equal(wrongTotal, result.Attempts[1].RawOutput);
        Assert.Equal(wrongTotal, gateway.Requests[1].FollowUps[0].Text);
        Assert.Equal(wrongTotal, gateway.Requests[2].FollowUps[2].Text);
        Assert.Equal(LlmTurnRole.Assistant, gateway.Requests[1].FollowUps[0].Role);
    }

    [Fact]
    public async Task Every_request_is_equal_with_no_reader_with_a_reader_and_with_the_switch_off()
    {
        var wrongTotal = ValidJson(o => SetTotal(o, "156.00"));
        string[] script = [wrongTotal, wrongTotal, ValidJson()];

        var none = new ScriptedGateway(script);
        await Extractor(none, null, Settings).ExtractAsync(Pdf, Context, TestContext.Current.CancellationToken);

        var on = new ScriptedGateway(script);
        await Extractor(on, new FakeReader(Decoded()), Settings).ExtractAsync(Pdf, Context, TestContext.Current.CancellationToken);

        var off = new ScriptedGateway(script);
        var offContext = Context with { Overrides = new ExtractionOverrides { AccessKeyBarcode = false } };
        await Extractor(off, new FakeReader(Decoded()), Settings).ExtractAsync(Pdf, offContext, TestContext.Current.CancellationToken);

        Assert.Equal(3, none.Requests.Count);
        Assert.Equal(3, on.Requests.Count);
        Assert.Equal(3, off.Requests.Count);
        for (var i = 0; i < 3; i++)
        {
            Assert.Equal(Snapshot(none.Requests[i]), Snapshot(on.Requests[i]));
            Assert.Equal(Snapshot(none.Requests[i]), Snapshot(off.Requests[i]));
        }
    }

    [Fact]
    public async Task A_correct_barcode_key_with_a_wrong_issuer_cnpj_is_validation_failed_and_the_cnpj_is_never_overwritten()
    {
        const string otherCnpj = "11444777000161";
        var text = ValidJson(o => ((JsonObject)o["issuer"]!)["cnpj"] = otherCnpj);
        var gateway = new ScriptedGateway(text);
        var extractor = Extractor(gateway, new FakeReader(Decoded()), Settings);

        var result = await extractor.ExtractAsync(Pdf, Context, TestContext.Current.CancellationToken);

        var first = result.Attempts[0];
        var failed = Assert.IsType<ExtractionOutcome.ValidationFailed>(first.Outcome);
        Assert.Contains(first.Findings, f => f.RuleId == RuleIds.KEY_ISSUER_CNPJ_MISMATCH);
        Assert.Equal(otherCnpj, failed.Candidate.Issuer.Cnpj);
        Assert.Equal(ValidKey, failed.Candidate.AccessKey);
        Assert.Equal(KeySources.BarcodeAgreed, first.Key!.KeySource);

        var feedback = gateway.Requests[1].FollowUps[1];
        Assert.Equal(LlmTurnRole.User, feedback.Role);
        var errors = first.Findings.Where(f => f.Severity == FindingSeverity.Error).ToList();
        Assert.Equal(RepairFeedback.Build(ExtractionContract.Default.RepairPrompt, errors, previousAnswerSchemaInvalid: false), feedback.Text);
        Assert.Contains(
            "The issuer CNPJ segment of the access key does not match the issuer CNPJ. Re-read the access key and the issuer CNPJ on the document.",
            feedback.Text,
            StringComparison.Ordinal);
        Assert.IsType<ExtractionOutcome.ValidationFailed>(result.Outcome);
    }

    [Fact]
    public async Task The_result_key_is_the_evidence_of_the_reported_attempt_including_the_spent_branch()
    {
        var swapped = Transpose(ValidKey);
        var wrongTotal = ValidJson(o =>
        {
            SetTotal(o, "156.00");
            o["access_key"] = swapped;
        });
        var gateway = new ScriptedGateway(wrongTotal, "garbage", "more garbage");
        var extractor = Extractor(gateway, new FakeReader(Decoded()), Settings);

        var result = await extractor.ExtractAsync(Pdf, Context, TestContext.Current.CancellationToken);

        Assert.Equal(3, result.Attempts.Count);
        Assert.IsType<ExtractionOutcome.ValidationFailed>(result.Outcome);
        Assert.Equal(KeySources.BarcodeCorrected, result.Key!.KeySource);
        Assert.Equal(swapped, result.Key.ModelAccessKey);
        Assert.Equal(result.Attempts[0].Key, result.Key);
        Assert.Null(result.Attempts[1].Key!.KeySource);
        Assert.Null(result.Attempts[2].Key!.KeySource);
    }

    [Fact]
    public async Task The_switch_off_in_the_settings_does_not_read_and_reports_nothing()
    {
        var reader = new FakeReader(Decoded());
        var extractor = Extractor(new ScriptedGateway(ValidJson()), reader, Settings with { AccessKeyBarcode = false });

        var result = await extractor.ExtractAsync(Pdf, Context, TestContext.Current.CancellationToken);

        Assert.Equal(0, reader.Calls);
        Assert.Null(result.Key);
        Assert.False(result.AccessKeyBarcode);
        Assert.All(result.Attempts, attempt => Assert.Null(attempt.Key));
    }

    [Fact]
    public async Task A_request_override_turns_the_switch_on_over_a_host_setting_of_off()
    {
        var reader = new FakeReader(Decoded());
        var context = Context with { Overrides = new ExtractionOverrides { AccessKeyBarcode = true } };
        var extractor = Extractor(new ScriptedGateway(ValidJson()), reader, Settings with { AccessKeyBarcode = false });

        var result = await extractor.ExtractAsync(Pdf, context, TestContext.Current.CancellationToken);

        Assert.Equal(1, reader.Calls);
        Assert.True(result.AccessKeyBarcode);
        Assert.Equal(KeySources.BarcodeAgreed, result.Key!.KeySource);
    }

    [Fact]
    public async Task A_request_override_turns_the_switch_off_over_a_host_setting_of_on()
    {
        var reader = new FakeReader(Decoded());
        var context = Context with { Overrides = new ExtractionOverrides { AccessKeyBarcode = false } };
        var extractor = Extractor(new ScriptedGateway(ValidJson()), reader, Settings with { AccessKeyBarcode = true });

        var result = await extractor.ExtractAsync(Pdf, context, TestContext.Current.CancellationToken);

        Assert.Equal(0, reader.Calls);
        Assert.False(result.AccessKeyBarcode);
        Assert.Null(result.Key);
    }

    [Fact]
    public async Task No_reader_with_the_setting_on_reports_the_switch_as_off()
    {
        var result = await ExtractWithAsync(null, ValidJson());

        Assert.False(result.AccessKeyBarcode);
        Assert.Null(result.Key);
    }

    public static TheoryData<string> ModelKeyShapes() => new()
    {
        "equal",
        "transposed",
        "short",
        "missing",
        "wrong_check_digit",
    };

    [Theory]
    [MemberData(nameof(ModelKeyShapes))]
    public async Task Whenever_the_barcode_decodes_the_returned_invoice_carries_exactly_the_barcode_key(string shape)
    {
        var text = ValidJson(o =>
        {
            switch (shape)
            {
                case "transposed":
                    o["access_key"] = Transpose(ValidKey);
                    break;
                case "short":
                    o["access_key"] = ValidKey[..43];
                    break;
                case "missing":
                    o.Remove("access_key");
                    break;
                case "wrong_check_digit":
                    o["access_key"] = ValidKey[..43] + ((ValidKey[43] - '0' + 3) % 10);
                    SetTotal(o, "156.00");
                    break;
            }
        });

        var result = await ExtractWithFakeAsync(Decoded(), text);

        Assert.Equal(BarcodeKeyStatus.Decoded, result.Key!.Barcode.Status);
        var invoice = result.Outcome switch
        {
            ExtractionOutcome.Success s => s.Invoice,
            ExtractionOutcome.ValidationFailed v => v.Candidate,
            _ => throw new Xunit.Sdk.XunitException($"Unexpected outcome {result.Outcome.Status} for {shape}."),
        };
        Assert.Equal(result.Key.Barcode.AccessKey, invoice.AccessKey);
        Assert.Equal(ValidKey, invoice.AccessKey);
    }

    // ---------------------------------------------------------------- helpers


    private static readonly byte[] Pdf = "%PDF-1.4\nsynthetic"u8.ToArray();

    private static readonly string ValidKey = JsonNode.Parse(ValidJson())!["access_key"]!.GetValue<string>();

    private static BarcodeKeyResult Decoded() => BarcodeKeyResult.Decoded(ValidKey, 220);

    /// <summary>The shared hand-checked fixture, read fresh per call so a test can mutate it.</summary>
    private static string ValidJson(Action<JsonObject>? mutate = null)
    {
        var invoice = JsonNode.Parse(File.ReadAllText(TestRepo.Path("data", "vectors", "valid-invoice.json")))!.AsObject();
        mutate?.Invoke(invoice);
        return invoice.ToJsonString();
    }

    private static void SetTotal(JsonObject invoice, string value) => ((JsonObject)invoice["totals"]!)["invoice_total"] = value;

    private static InvoiceExtractor Extractor(ILlmGateway gateway, IAccessKeyBarcodeReader? reader, ExtractionSettings settings) =>
        new(gateway, ExtractionContract.Default, settings, new InvoiceValidator(new ValidationOptions()), reader);

    private static Task<ExtractionResult> ExtractWithAsync(IAccessKeyBarcodeReader? reader, string text) =>
        Extractor(new ScriptedGateway(text), reader, Settings).ExtractAsync(Pdf, Context, TestContext.Current.CancellationToken);

    private static Task<ExtractionResult> ExtractWithFakeAsync(BarcodeKeyResult barcode, string text) =>
        ExtractWithAsync(new FakeReader(barcode), text);

    /// <summary>Every public property of a request as text, so two requests compare by value (lists by element).</summary>
    private static string Snapshot(LlmRequest request)
    {
        var builder = new System.Text.StringBuilder();
        foreach (var property in typeof(LlmRequest).GetProperties().Where(p => p.Name != "EqualityContract").OrderBy(p => p.Name, StringComparer.Ordinal))
        {
            builder.Append(property.Name).Append('=');
            switch (property.GetValue(request))
            {
                case LlmDocument document:
                    builder.Append(document.MediaType).Append(':').Append(Convert.ToHexString(document.Content.Span));
                    break;
                case IReadOnlyList<LlmTurn> turns:
                    foreach (var turn in turns)
                    {
                        builder.Append('[').Append(turn.Role).Append('|').Append(turn.Text).Append('|')
                            .Append(turn.Blocks.Count).Append('|').Append(turn.ToolResults.Count).Append(']');
                    }

                    break;
                case IReadOnlyList<LlmToolDefinition> tools:
                    builder.Append(tools.Count);
                    break;
                case var value:
                    builder.Append(value);
                    break;
            }

            builder.Append('\n');
        }

        return builder.ToString();
    }

    /// <summary>A reader that returns one fixed result and counts the calls.</summary>
    private sealed class FakeReader(BarcodeKeyResult result) : IAccessKeyBarcodeReader
    {
        public int Calls { get; private set; }

        public BarcodeKeyResult Read(ReadOnlyMemory<byte> pdf)
        {
            Calls++;
            return result;
        }
    }

    private sealed class FailingGateway : ILlmGateway
    {
        public Task<LlmResponse> CompleteAsync(LlmRequest request, CancellationToken cancellationToken) =>
            throw new LlmGatewayException(LlmFailureKind.Overloaded, "boom", 529, "req_1");
    }

    /// <summary>Swaps the first pair of adjacent, different characters (the corruptions.py digit_transposition rule).</summary>
    private static string Transpose(string key)
    {
        for (var i = 0; i + 1 < key.Length; i++)
        {
            if (key[i] != key[i + 1])
            {
                var chars = key.ToCharArray();
                (chars[i], chars[i + 1]) = (chars[i + 1], chars[i]);
                return new string(chars);
            }
        }

        throw new InvalidOperationException("The key has no adjacent different characters.");
    }

    private static string AnswerFor(Invoice invoice, Action<JsonObject>? mutate = null)
    {
        var node = JsonNode.Parse(JsonSerializer.Serialize(invoice, Wire.Options))!.AsObject();
        mutate?.Invoke(node);
        return node.ToJsonString();
    }

    private static LlmResponse Response(string text, LlmStopReason stopReason = LlmStopReason.EndTurn) =>
        new(
            text,
            stopReason,
            null,
            new LlmUsage(10, 20, 0, 0, 0),
            ModelName,
            "returned-model",
            "msg_1",
            TimeSpan.FromMilliseconds(5),
            1);

    /// <summary>Answers each request with the next scripted text (the last one repeats) and records the requests.</summary>
    private sealed class ScriptedGateway(LlmStopReason stopReason, params string[] texts) : ILlmGateway
    {
        public ScriptedGateway(params string[] texts)
            : this(LlmStopReason.EndTurn, texts)
        {
        }

        public List<LlmRequest> Requests { get; } = [];

        public Task<LlmResponse> CompleteAsync(LlmRequest request, CancellationToken cancellationToken)
        {
            var text = texts[Math.Min(Requests.Count, texts.Length - 1)];
            Requests.Add(request);
            return Task.FromResult(Response(text, stopReason));
        }
    }
}

/// <summary>Paths into the repository for tests that read committed data.</summary>
internal static class TestRepo
{
    private static readonly Lazy<string> RootDirectory = new(FindRoot);

    public static string Path(params string[] parts) => System.IO.Path.Combine([RootDirectory.Value, .. parts]);

    public static byte[] ReadBytes(params string[] parts) => File.ReadAllBytes(Path(parts));

    private static string FindRoot()
    {
        var directory = new DirectoryInfo(AppContext.BaseDirectory);
        while (directory is not null)
        {
            if (File.Exists(System.IO.Path.Combine(directory.FullName, "dotnet", "Carimbo.slnx")))
            {
                return directory.FullName;
            }

            directory = directory.Parent;
        }

        throw new InvalidOperationException("Could not find the repo root (dotnet/Carimbo.slnx) above " + AppContext.BaseDirectory);
    }
}
