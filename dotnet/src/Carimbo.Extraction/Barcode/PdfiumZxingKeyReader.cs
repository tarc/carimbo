using Carimbo.Validation;
using PDFtoImage;
using PDFtoImage.Exceptions;
using SkiaSharp;
using ZXingCpp;

namespace Carimbo.Extraction.Barcode;

/// <summary>
/// Decodes the Code 128 access key of a DANFE with PDFium (PDFtoImage) and zxing-cpp (ZXingCpp), page 1 only, at 220
/// then 300 DPI (DECISIONS D-64). A text counts only when <see cref="Identifiers.IsValidAccessKey"/> accepts it, and
/// the ladder stops at the first resolution that gives a decision. The reader never throws for document content and
/// reports only the five fixed <see cref="BarcodeReasons"/>: no message, path or value leaves it.
/// </summary>
public sealed class PdfiumZxingKeyReader : IAccessKeyBarcodeReader
{
    /// <summary>The most pixels one rendered page may have at any resolution of the ladder (DECISIONS D-64).</summary>
    public const long MaxPixels = 25_000_000;

    private const double PointsPerInch = 72.0;

    private readonly Func<SKBitmap, IReadOnlyList<string>> decode;

    /// <summary>Reads with the real zxing-cpp decode. This is the constructor the Api composes.</summary>
    public PdfiumZxingKeyReader()
        : this(bitmap => DecodeCode128(bitmap, ToGray))
    {
    }

    /// <summary>
    /// Tests only: replaces the decode of one rendered page, to produce reasons a real PDF cannot (invalid_key,
    /// ambiguous). Rendering, the page count, the pixel budget, the ladder and the choice of key run unchanged. It stays
    /// internal, visible to Carimbo.Extraction.Tests only, so nothing outside the tests can forge a barcode key.
    /// </summary>
    internal PdfiumZxingKeyReader(Func<SKBitmap, IReadOnlyList<string>> decode)
    {
        this.decode = decode ?? throw new ArgumentNullException(nameof(decode));
    }

    /// <summary>The resolutions page 1 is rendered at, in order.</summary>
    public static IReadOnlyList<int> DpiLadder { get; } = [220, 300];

    /// <summary>
    /// The decision over the Code 128 texts read at one resolution: exactly one distinct valid access key is decoded,
    /// more than one is ambiguous, and none is null (the ladder moves on).
    /// </summary>
    public static BarcodeKeyResult? ChooseKey(IReadOnlyCollection<string> texts, int dpi)
    {
        ArgumentNullException.ThrowIfNull(texts);

        var valid = texts.Where(Identifiers.IsValidAccessKey).Distinct(StringComparer.Ordinal).ToList();
        return valid.Count switch
        {
            0 => null,
            1 => BarcodeKeyResult.Decoded(valid[0], dpi),
            _ => BarcodeKeyResult.Unreadable(BarcodeReasons.Ambiguous),
        };
    }

    public BarcodeKeyResult Read(ReadOnlyMemory<byte> pdf)
    {
        var bytes = pdf.ToArray();
        try
        {
            if (Conversion.GetPageCount(bytes) < 1)
            {
                return BarcodeKeyResult.Unreadable(BarcodeReasons.PdfUnreadable);
            }

            // Only page 1 is ever asked for: a page index out of range raises ArgumentOutOfRangeException.
            var size = Conversion.GetPageSize(bytes, 0);
            double widthPoints = size.Width;
            double heightPoints = size.Height;
            if (!(widthPoints > 0) || !(heightPoints > 0))
            {
                return BarcodeKeyResult.Unreadable(BarcodeReasons.PdfUnreadable);
            }

            var anyText = false;
            foreach (var dpi in DpiLadder)
            {
                // The budget is checked before rendering: a hostile MediaBox must not allocate gigabytes (T-07-03).
                var pixels = widthPoints / PointsPerInch * dpi * (heightPoints / PointsPerInch * dpi);
                if (!(pixels <= MaxPixels))
                {
                    return BarcodeKeyResult.Unreadable(BarcodeReasons.PageTooLarge);
                }

                var texts = Render(bytes, dpi);
                anyText |= texts.Count > 0;
                if (ChooseKey(texts, dpi) is { } chosen)
                {
                    return chosen;
                }
            }

            return BarcodeKeyResult.Unreadable(anyText ? BarcodeReasons.InvalidKey : BarcodeReasons.NoSymbol);
        }
        catch (PdfException)
        {
            // Only the renderer's own family: a programming error must still surface.
            return BarcodeKeyResult.Unreadable(BarcodeReasons.PdfUnreadable);
        }
    }

    private IReadOnlyList<string> Render(byte[] pdf, int dpi)
    {
        using var bitmap = Conversion.ToImage(pdf, 0, options: new RenderOptions(Dpi: dpi));
        return decode(bitmap);
    }

    private static SKBitmap? ToGray(SKBitmap bitmap) => bitmap.Copy(SKColorType.Gray8);

    /// <summary>
    /// Decodes the Code 128 texts of one rendered page. <paramref name="toGray"/> is the gray conversion, a parameter so
    /// a test can make it fail: <see cref="SKBitmap.Copy(SKColorType)"/> returns null when the conversion or the
    /// allocation fails, and that is "nothing decoded" (no_symbol), not a null dereference that would escape the
    /// never-throws-for-document-content contract.
    /// </summary>
    internal static IReadOnlyList<string> DecodeCode128(SKBitmap bitmap, Func<SKBitmap, SKBitmap?> toGray)
    {
        using var gray = toGray(bitmap);
        if (gray is null)
        {
            return [];
        }

        // The reader keeps its TryHarder, TryRotate and TryDownscale defaults: switching them off decoded 0 of 54 (RESEARCH).
        // The row stride is passed rather than assumed to be tight: Skia pads Gray8 rows only if it ever chooses to.
        var view = new ImageView(gray.GetPixels(), gray.Info.Width, gray.Info.Height, ImageFormat.Lum, gray.RowBytes);
        var reader = new BarcodeReader { Formats = BarcodeFormat.Code128 };
        return [.. reader.From(view).Select(result => result.Text)];
    }
}
