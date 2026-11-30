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

    // ---------------------------------------------------------------- helpers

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
    private sealed class ScriptedGateway(params string[] texts) : ILlmGateway
    {
        public List<LlmRequest> Requests { get; } = [];

        public Task<LlmResponse> CompleteAsync(LlmRequest request, CancellationToken cancellationToken)
        {
            var text = texts[Math.Min(Requests.Count, texts.Length - 1)];
            Requests.Add(request);
            return Task.FromResult(Response(text));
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
