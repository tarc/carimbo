namespace DecisionCases;

/// <summary>
/// The write-mode file handling of data/decision, apart from the process so a test can run it on a temporary directory.
/// The generator owns only the case files directly under cases/ and the three top-level files it renders; anything
/// else a person put there is left alone and listed (D-06).
/// </summary>
internal static class DecisionDirectory
{
    private static readonly HashSet<string> OwnedTopLevel = new(["manifest.json", "policy.json", "expected.json"], StringComparer.Ordinal);

    public static IEnumerable<string> ExistingFiles(string directory) =>
        Directory.Exists(directory)
            ? Directory.EnumerateFiles(directory, "*", SearchOption.AllDirectories)
                .Select(path => Path.GetRelativePath(directory, path).Replace(Path.DirectorySeparatorChar, '/'))
            : [];

    /// <summary>
    /// Writes every output, removes the stale files the generator owns, and returns the other files it left in place,
    /// in ordinal order. Each action is logged with <paramref name="displayPrefix"/> before the relative path.
    /// </summary>
    public static IReadOnlyList<string> Write(
        string directory,
        IReadOnlyDictionary<string, byte[]> outputs,
        TextWriter log,
        string displayPrefix = "data/decision/")
    {
        foreach (var (relativePath, bytes) in outputs)
        {
            var path = Path.Combine(directory, relativePath);
            Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            File.WriteAllBytes(path, bytes);
            log.Write("wrote " + displayPrefix + relativePath + "\n");
        }

        var kept = new List<string>();
        foreach (var relativePath in ExistingFiles(directory)
                     .Where(relativePath => !outputs.ContainsKey(relativePath))
                     .Order(StringComparer.Ordinal))
        {
            if (IsOwned(relativePath))
            {
                File.Delete(Path.Combine(directory, relativePath));
                log.Write("removed " + displayPrefix + relativePath + "\n");
            }
            else
            {
                kept.Add(relativePath);
                log.Write("kept (not generated): " + displayPrefix + relativePath + "\n");
            }
        }

        return kept;
    }

    private static bool IsOwned(string relativePath) =>
        OwnedTopLevel.Contains(relativePath) ||
        (relativePath.StartsWith("cases/", StringComparison.Ordinal) &&
         relativePath.EndsWith(".json", StringComparison.Ordinal) &&
         relativePath.IndexOf('/', "cases/".Length) < 0);
}
