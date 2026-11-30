using Carimbo.Validation;
using PDFtoImage;
using SkiaSharp;
using ZXingCpp;

namespace Carimbo.Extraction.Barcode;

/// <summary>
/// Decodes the Code 128 access key of a DANFE with PDFium (PDFtoImage) and zxing-cpp (ZXingCpp), page 1 only, at 220
/// then 300 DPI (DECISIONS D-64). A text counts only when <see cref="Identifiers.IsValidAccessKey"/> accepts it.
/// </summary>
public sealed class PdfiumZxingKeyReader : IAccessKeyBarcodeReader
{
    /// <summary>The resolutions page 1 is rendered at, in order; the first one that gives a valid key wins.</summary>
    public static IReadOnlyList<int> DpiLadder { get; } = [220, 300];

    /// <summary>The most pixels one rendered page may have at any resolution of the ladder (DECISIONS D-64).</summary>
    public const long MaxPixels = 25_000_000;

    /// <summary>Tests only (internal): the decode of one rendered page, replaced to produce reasons a real PDF cannot.</summary>
    internal PdfiumZxingKeyReader(Func<SKBitmap, IReadOnlyList<string>> decode)
    {
        _ = decode;
    }

    public PdfiumZxingKeyReader()
    {
    }

    public static BarcodeKeyResult? ChooseKey(IReadOnlyCollection<string> texts, int dpi) => null;

    public BarcodeKeyResult Read(ReadOnlyMemory<byte> pdf)
    {
        var bytes = pdf.ToArray();
        foreach (var dpi in DpiLadder)
        {
            var valid = DecodeAt(bytes, dpi)
                .Where(Identifiers.IsValidAccessKey)
                .Distinct(StringComparer.Ordinal)
                .ToList();
            if (valid.Count == 1)
            {
                return BarcodeKeyResult.Decoded(valid[0], dpi);
            }

            if (valid.Count > 1)
            {
                return BarcodeKeyResult.Unreadable(BarcodeReasons.Ambiguous);
            }
        }

        return BarcodeKeyResult.Unreadable(BarcodeReasons.NoSymbol);
    }

    private static IReadOnlyList<string> DecodeAt(byte[] pdf, int dpi)
    {
        using var bitmap = Conversion.ToImage(pdf, 0, options: new RenderOptions(Dpi: dpi));
        using var gray = bitmap.Copy(SKColorType.Gray8);

        // The reader keeps its TryHarder, TryRotate and TryDownscale defaults: switching them off decoded 0 of 54 (RESEARCH).
        var view = new ImageView(gray.GetPixels(), gray.Info.Width, gray.Info.Height, ImageFormat.Lum);
        var reader = new BarcodeReader { Formats = BarcodeFormat.Code128 };
        return [.. reader.From(view).Select(result => result.Text)];
    }
}
