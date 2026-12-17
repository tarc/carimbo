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
        foreach (var (relativePath, owned) in Leftovers(directory, outputs))
        {
            if (owned)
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

    /// <summary>
    /// The check-mode counterpart of <see cref="Write"/>: compares the directory with <paramref name="outputs"/>.
    /// <c>Stale</c> holds what a rerun of the generator fixes (a missing or different output, or an owned file it no longer
    /// produces). <c>Extra</c> holds the files write mode keeps, which only a person can remove (WR-04). Both are relative
    /// paths in ordinal order.
    /// </summary>
    public static (IReadOnlyList<string> Stale, IReadOnlyList<string> Extra) Check(
        string directory,
        IReadOnlyDictionary<string, byte[]> outputs)
    {
        var stale = new List<string>();
        foreach (var (relativePath, bytes) in outputs.OrderBy(pair => pair.Key, StringComparer.Ordinal))
        {
            var path = Path.Combine(directory, relativePath);
            var current = File.Exists(path) ? File.ReadAllBytes(path) : null;
            if (current is null || !current.AsSpan().SequenceEqual(bytes))
            {
                stale.Add(relativePath);
            }
        }

        var extra = new List<string>();
        foreach (var (relativePath, owned) in Leftovers(directory, outputs))
        {
            (owned ? stale : extra).Add(relativePath);
        }

        return (stale, extra);
    }

    /// <summary>
    /// The files in <paramref name="directory"/> that <paramref name="outputs"/> does not produce, in ordinal order, each
    /// with whether the generator owns it. The one classification both <see cref="Write"/> and <see cref="Check"/> use, so
    /// the two modes cannot disagree about what a rerun deletes and what it keeps (WR-04, IN-05).
    /// </summary>
    private static IEnumerable<(string RelativePath, bool Owned)> Leftovers(
        string directory,
        IReadOnlyDictionary<string, byte[]> outputs) =>
        ExistingFiles(directory)
            .Where(relativePath => !outputs.ContainsKey(relativePath))
            .Order(StringComparer.Ordinal)
            .Select(relativePath => (relativePath, IsOwned(relativePath)))
            .ToList();

    private static bool IsOwned(string relativePath) =>
        OwnedTopLevel.Contains(relativePath) ||
        (relativePath.StartsWith("cases/", StringComparison.Ordinal) &&
         relativePath.EndsWith(".json", StringComparison.Ordinal) &&
         relativePath.IndexOf('/', "cases/".Length) < 0);
}
