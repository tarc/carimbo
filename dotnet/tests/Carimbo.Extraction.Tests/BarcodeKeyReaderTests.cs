using System.Globalization;
using System.Text;
using System.Text.Json;
using System.Xml.Linq;
using Carimbo.Extraction.Barcode;
using Carimbo.Validation;
using SkiaSharp;
using Xunit;

namespace Carimbo.Extraction.Tests;

/// <summary>
/// The barcode reader (DECISIONS D-64, DGEN-01) over every committed dev case of data/dataset and every data/skeleton
/// case, and the five typed reasons. No test-split PDF is opened here (D-48).
/// </summary>
public class BarcodeKeyReaderTests
{
    private const string Prefix43 = "3526031122233300018155001000000123100001234";

    [Fact]
    public void Every_dev_case_the_manifest_calls_readable_decodes_to_its_xml_key()
    {
        var reader = new PdfiumZxingKeyReader();
        var decodedAt = new SortedDictionary<int, int>();
        var failures = new List<string>();
        var readable = 0;
        var decoded = 0;

        foreach (var (caseId, pdf, xml, barcodeReadable) in DevCases())
        {
            var result = reader.Read(File.ReadAllBytes(pdf));
            if (result.Status == BarcodeKeyStatus.Decoded)
            {
                decoded++;
                decodedAt[result.Dpi!.Value] = decodedAt.GetValueOrDefault(result.Dpi.Value) + 1;
            }

            if (!barcodeReadable)
            {
                continue;
            }

            readable++;
            if (result.Status != BarcodeKeyStatus.Decoded || result.AccessKey != XmlKey(xml))
            {
                failures.Add($"{caseId}: {result.Status} {result.Reason}");
            }
        }

        TestContext.Current.SendDiagnosticMessage(
            "dev cases decoded: {0} of {1} (readable per manifest: {2}); by DPI: {3}",
            decoded,
            DevCases().Count(),
            readable,
            string.Join(", ", decodedAt.Select(pair => $"{pair.Key} DPI: {pair.Value}")));
        Assert.Empty(failures);
        Assert.True(readable >= 37, $"The manifest lists {readable} readable dev cases, expected at least 37.");
        Assert.True(decoded >= 37, $"Only {decoded} dev cases decoded.");
    }

    [Fact]
    public void No_dev_or_skeleton_pdf_decodes_to_a_key_other_than_its_xml_key()
    {
        var reader = new PdfiumZxingKeyReader();
        var wrong = new List<string>();
        var cases = DevCases().Select(c => (c.CaseId, c.Pdf, c.Xml)).Concat(SkeletonCases()).ToList();

        foreach (var (caseId, pdf, xml) in cases)
        {
            var result = reader.Read(File.ReadAllBytes(pdf));
            if (result.Status == BarcodeKeyStatus.Decoded && result.AccessKey != XmlKey(xml))
            {
                wrong.Add(caseId);
            }
        }

        Assert.True(cases.Count >= 57, $"Expected 54 dev and 3 skeleton cases, found {cases.Count}.");
        Assert.Empty(wrong);
    }

    [Theory]
    [InlineData("%PDF-1.4\n garbage")]
    [InlineData("")]
    [InlineData("%PDF-")]
    public void Bytes_that_are_not_a_pdf_are_unreadable_as_pdf_unreadable_and_never_throw(string content)
    {
        var result = new PdfiumZxingKeyReader().Read(Encoding.ASCII.GetBytes(content));

        Assert.Equal(BarcodeKeyStatus.Unreadable, result.Status);
        Assert.Equal(BarcodeReasons.PdfUnreadable, result.Reason);
        Assert.Null(result.AccessKey);
        Assert.Null(result.Dpi);
    }

    [Fact]
    public void A_page_over_the_pixel_budget_is_page_too_large_and_is_never_rendered()
    {
        var calls = new DecodeCalls(["unused"]);
        var reader = new PdfiumZxingKeyReader(calls.Decode);

        var result = reader.Read(OnePagePdf(3000, 3000));

        Assert.Equal(BarcodeKeyStatus.Unreadable, result.Status);
        Assert.Equal(BarcodeReasons.PageTooLarge, result.Reason);
        Assert.Equal(0, calls.Count);
    }

    [Fact]
    public void An_a4_dev_page_is_within_the_budget_and_is_rendered()
    {
        var calls = new DecodeCalls([]);

        _ = new PdfiumZxingKeyReader(calls.Decode).Read(TestRepo.ReadBytes("data", "dataset", "nfe-0002.pdf"));

        Assert.True(calls.Count >= 1);
        Assert.True(PdfiumZxingKeyReader.MaxPixels == 25_000_000);
        Assert.Equal([220, 300], PdfiumZxingKeyReader.DpiLadder);
    }

    [Fact]
    public void A_blank_page_is_no_symbol_through_read()
    {
        var result = new PdfiumZxingKeyReader().Read(OnePagePdf(595, 842));

        Assert.Equal(BarcodeKeyStatus.Unreadable, result.Status);
        Assert.Equal(BarcodeReasons.NoSymbol, result.Reason);
        Assert.Null(result.Dpi);
        Assert.Null(result.AccessKey);
    }

    [Fact]
    public void A_readable_symbol_that_is_not_an_access_key_is_invalid_key_after_both_resolutions()
    {
        var calls = new DecodeCalls(["123"]);
        var reader = new PdfiumZxingKeyReader(calls.Decode);

        var result = reader.Read(TestRepo.ReadBytes("data", "dataset", "nfe-0002.pdf"));

        Assert.Equal(BarcodeKeyStatus.Unreadable, result.Status);
        Assert.Equal(BarcodeReasons.InvalidKey, result.Reason);
        Assert.Equal(2, calls.Count);
    }

    [Fact]
    public void Two_distinct_valid_keys_at_the_first_resolution_are_ambiguous_and_the_next_one_is_not_tried()
    {
        var calls = new DecodeCalls([ValidKey(Prefix43), ValidKey(Prefix43[..42] + "9")]);
        var reader = new PdfiumZxingKeyReader(calls.Decode);

        var result = reader.Read(TestRepo.ReadBytes("data", "dataset", "nfe-0002.pdf"));

        Assert.Equal(BarcodeKeyStatus.Unreadable, result.Status);
        Assert.Equal(BarcodeReasons.Ambiguous, result.Reason);
        Assert.Equal(1, calls.Count);
    }

    [Fact]
    public void A_valid_key_at_the_first_resolution_is_decoded_without_trying_the_next_one()
    {
        var key = ValidKey(Prefix43);
        var calls = new DecodeCalls(["123", key, key]);

        var result = new PdfiumZxingKeyReader(calls.Decode).Read(TestRepo.ReadBytes("data", "dataset", "nfe-0002.pdf"));

        Assert.Equal(BarcodeKeyStatus.Decoded, result.Status);
        Assert.Equal(key, result.AccessKey);
        Assert.Equal(220, result.Dpi);
        Assert.Equal(1, calls.Count);
    }

    [Fact]
    public void Choosing_between_two_distinct_valid_keys_is_ambiguous()
    {
        var result = PdfiumZxingKeyReader.ChooseKey([ValidKey(Prefix43), ValidKey(Prefix43[..42] + "9")], 220);

        Assert.NotNull(result);
        Assert.Equal(BarcodeKeyStatus.Unreadable, result.Status);
        Assert.Equal(BarcodeReasons.Ambiguous, result.Reason);
    }

    [Fact]
    public void Choosing_the_same_valid_key_twice_is_decoded()
    {
        var key = ValidKey(Prefix43);

        var result = PdfiumZxingKeyReader.ChooseKey([key, key], 300);

        Assert.NotNull(result);
        Assert.Equal(BarcodeKeyStatus.Decoded, result.Status);
        Assert.Equal(key, result.AccessKey);
        Assert.Equal(300, result.Dpi);
    }

    [Fact]
    public void Choosing_among_texts_that_are_not_valid_keys_gives_null()
    {
        var wrongDigit = Prefix43 + (((Identifiers.AccessKeyCheckDigit(Prefix43) + 1) % 10).ToString(CultureInfo.InvariantCulture));

        Assert.Null(PdfiumZxingKeyReader.ChooseKey(["123", wrongDigit, string.Empty], 220));
    }

    [Fact]
    public void A_failed_gray_conversion_decodes_nothing_instead_of_throwing()
    {
        // SKBitmap.Copy returns null when the conversion or the allocation fails; the page then yields no text, which
        // the reader reports as no_symbol, and nothing escapes (IN-05).
        using var page = new SKBitmap(8, 8);

        var texts = PdfiumZxingKeyReader.DecodeCode128(page, _ => null);

        Assert.Empty(texts);
    }

    [Fact]
    public void A_gray_page_with_no_barcode_decodes_to_no_text()
    {
        using var page = new SKBitmap(64, 64);
        page.Erase(SKColors.White);

        var texts = PdfiumZxingKeyReader.DecodeCode128(page, bitmap => bitmap.Copy(SKColorType.Gray8));

        Assert.Empty(texts);
    }

    // ---------------------------------------------------------------- helpers

    private static string ValidKey(string prefix43) =>
        prefix43 + Identifiers.AccessKeyCheckDigit(prefix43).ToString(CultureInfo.InvariantCulture);

    /// <summary>Counts decode calls and answers every rendering with the same texts.</summary>
    private sealed class DecodeCalls(IReadOnlyList<string> texts)
    {
        public int Count { get; private set; }

        public IReadOnlyList<string> Decode(SKBitmap bitmap)
        {
            Assert.True(bitmap.Width > 0 && bitmap.Height > 0);
            Count++;
            return texts;
        }
    }

    private static IEnumerable<(string CaseId, string Pdf, string Xml, bool BarcodeReadable)> DevCases()
    {
        using var manifest = JsonDocument.Parse(File.ReadAllText(TestRepo.Path("data", "dataset", "manifest.json")));
        foreach (var entry in manifest.RootElement.GetProperty("cases").EnumerateArray())
        {
            if (entry.GetProperty("split").GetString() != "dev")
            {
                continue;
            }

            yield return (
                entry.GetProperty("case_id").GetString()!,
                TestRepo.Path("data", "dataset", entry.GetProperty("pdf").GetString()!),
                TestRepo.Path("data", "dataset", entry.GetProperty("xml").GetString()!),
                entry.GetProperty("barcode_readable").GetBoolean());
        }
    }

    private static IEnumerable<(string CaseId, string Pdf, string Xml)> SkeletonCases()
    {
        using var manifest = JsonDocument.Parse(File.ReadAllText(TestRepo.Path("data", "skeleton", "manifest.json")));
        foreach (var entry in manifest.RootElement.GetProperty("cases").EnumerateArray())
        {
            yield return (
                entry.GetProperty("case_id").GetString()!,
                TestRepo.Path("data", "skeleton", entry.GetProperty("pdf").GetString()!),
                TestRepo.Path("data", "skeleton", entry.GetProperty("xml").GetString()!));
        }
    }

    /// <summary>The access key of an NF-e XML: the Id attribute of infNFe minus its NFe prefix.</summary>
    private static string XmlKey(string xmlPath)
    {
        var inf = XDocument.Load(xmlPath).Descendants().First(e => e.Name.LocalName == "infNFe");
        return inf.Attribute("Id")!.Value["NFe".Length..];
    }

    /// <summary>A minimal one-page PDF with the given MediaBox in points, an empty content stream and correct xref offsets.</summary>
    private static byte[] OnePagePdf(int width, int height)
    {
        var objects = new[]
        {
            "<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            string.Create(CultureInfo.InvariantCulture, $"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} {height}] /Contents 4 0 R >>"),
            "<< /Length 0 >>\nstream\n\nendstream",
        };

        var builder = new StringBuilder("%PDF-1.4\n");
        var offsets = new List<int>();
        for (var i = 0; i < objects.Length; i++)
        {
            offsets.Add(builder.Length);
            builder.Append(CultureInfo.InvariantCulture, $"{i + 1} 0 obj\n{objects[i]}\nendobj\n");
        }

        var xref = builder.Length;
        builder.Append(CultureInfo.InvariantCulture, $"xref\n0 {objects.Length + 1}\n0000000000 65535 f \n");
        foreach (var offset in offsets)
        {
            builder.Append(CultureInfo.InvariantCulture, $"{offset:D10} 00000 n \n");
        }

        builder.Append(CultureInfo.InvariantCulture, $"trailer\n<< /Size {objects.Length + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n");
        return Encoding.ASCII.GetBytes(builder.ToString());
    }
}
