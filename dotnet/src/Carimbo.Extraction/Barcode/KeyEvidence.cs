namespace Carimbo.Extraction.Barcode;

/// <summary>
/// Where the access key of the reported attempt came from (D-64). <see cref="KeySource"/> is null when the attempt
/// produced no parsed candidate (refused, truncated, infrastructure failure, non-JSON answer);
/// <see cref="ModelAccessKey"/> is what the model alone answered, kept when the barcode key replaced it;
/// <see cref="Barcode"/> is the decode of the request, the same on every attempt.
/// </summary>
public sealed record KeyEvidence(string? KeySource, string? ModelAccessKey, BarcodeKeyResult Barcode);

/// <summary>The values of <see cref="KeyEvidence.KeySource"/>.</summary>
public static class KeySources
{
    /// <summary>The barcode decoded and the model's key was the same.</summary>
    public const string BarcodeAgreed = "barcode_agreed";

    /// <summary>The barcode decoded and replaced a model key that differed, was malformed or was missing.</summary>
    public const string BarcodeCorrected = "barcode_corrected";

    /// <summary>The barcode was unreadable, so the model's key stands.</summary>
    public const string ModelFallback = "model_fallback";
}
