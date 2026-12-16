namespace DecisionCases;

/// <summary>The write-mode file handling of data/decision, apart from the process so a test can run it on a temporary directory.</summary>
internal static class DecisionDirectory
{
    public static IEnumerable<string> ExistingFiles(string directory) =>
        Directory.Exists(directory)
            ? Directory.EnumerateFiles(directory, "*", SearchOption.AllDirectories)
                .Select(path => Path.GetRelativePath(directory, path).Replace(Path.DirectorySeparatorChar, '/'))
            : [];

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

        foreach (var relativePath in ExistingFiles(directory).Where(relativePath => !outputs.ContainsKey(relativePath)))
        {
            File.Delete(Path.Combine(directory, relativePath));
            log.Write("removed " + displayPrefix + relativePath + "\n");
        }

        return [];
    }
}
