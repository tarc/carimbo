namespace Carimbo.Extraction.Barcode;

/// <summary>Whether the DANFE barcode gave a usable access key.</summary>
public enum BarcodeKeyStatus
{
    Decoded,
    Unreadable,
}

/// <summary>
/// What reading the barcode of a DANFE gave (DECISIONS D-64). A decoded key always passes the access-key pattern and
/// check digit. An unreadable result carries one of the <see cref="BarcodeReasons"/> and never any text from the
/// document or from the decoder.
/// </summary>
public sealed record BarcodeKeyResult(BarcodeKeyStatus Status, string? AccessKey, int? Dpi, string? Reason)
{
    public static BarcodeKeyResult Decoded(string accessKey, int dpi) =>
        new(BarcodeKeyStatus.Decoded, accessKey, dpi, null);

    public static BarcodeKeyResult Unreadable(string reason) =>
        new(BarcodeKeyStatus.Unreadable, null, null, reason);
}

/// <summary>The stable reasons an access key could not be read from the barcode (D-64).</summary>
public static class BarcodeReasons
{
    /// <summary>No Code 128 symbol was found on page 1 at any resolution of the ladder.</summary>
    public const string NoSymbol = "no_symbol";

    /// <summary>A symbol was read but none of its texts is a valid access key.</summary>
    public const string InvalidKey = "invalid_key";

    /// <summary>More than one distinct valid key was read at the same resolution.</summary>
    public const string Ambiguous = "ambiguous";

    /// <summary>The bytes are not a PDF the renderer can open.</summary>
    public const string PdfUnreadable = "pdf_unreadable";

    /// <summary>Page 1 would exceed the pixel budget at a resolution of the ladder, so it is never rendered.</summary>
    public const string PageTooLarge = "page_too_large";
}

/// <summary>Reads the access key printed as a Code 128 barcode on page 1 of a DANFE PDF.</summary>
public interface IAccessKeyBarcodeReader
{
    /// <summary>
    /// Decodes page 1 of <paramref name="pdf"/>. Never throws for document content: a PDF that cannot be opened, a huge
    /// page, a page without a symbol and a symbol that is not a valid access key all come back as an unreadable result.
    /// </summary>
    BarcodeKeyResult Read(ReadOnlyMemory<byte> pdf);
}
