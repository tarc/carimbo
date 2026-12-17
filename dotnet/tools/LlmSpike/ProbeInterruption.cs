using System.Globalization;
using System.Text;

/// <summary>
/// The one interruption and crash wrapper of the four live probes (D-07, IN-03). A probe's paid section runs inside
/// <see cref="RunAsync"/>; on Ctrl-C or on any unexpected exception it writes what the probe already holds in memory
/// to a git-ignored sidecar under <c>evals/runs/probes/</c>, prints the spend and the sidecar path, and returns a
/// non-zero exit code. It never touches the probe's committed <c>--out</c> document, and it records exception type
/// names only: never an exception message, a key, a prompt, a tool result or model text (T-11-09).
/// </summary>
internal static class ProbeInterruption
{
    public const int InterruptedExitCode = 130;

    public const int CrashedExitCode = 70;

    /// <summary>The sidecar directory of the repository the process runs in: <c>evals/runs/probes</c> (git-ignored).</summary>
    public static string DefaultSidecarDirectory()
    {
        foreach (var start in new[] { Directory.GetCurrentDirectory(), AppContext.BaseDirectory })
        {
            for (var dir = new DirectoryInfo(start); dir is not null; dir = dir.Parent)
            {
                if (File.Exists(Path.Combine(dir.FullName, "dotnet", "Carimbo.slnx")))
                {
                    return Path.Combine(dir.FullName, "evals", "runs", "probes");
                }
            }
        }

        throw new InvalidOperationException("the repository root (the folder holding dotnet/Carimbo.slnx) was not found, so there is nowhere to keep a partial probe record");
    }

    /// <summary>
    /// Runs <paramref name="body"/> and returns its exit code unchanged. When the body ends in an
    /// <see cref="OperationCanceledException"/> and <paramref name="userCancellation"/> (the token the Ctrl-C handler
    /// cancels) is cancelled, it calls <paramref name="onAbort"/>, writes the sidecar noted <c>interrupted</c> and returns
    /// 130. Any other exception, a request timeout (<see cref="TaskCanceledException"/>) included, does the same noted
    /// <c>crashed (Type)</c> and returns 70. The console line goes to <paramref name="console"/> (default
    /// <see cref="Console.Out"/>), so a test can read it without swapping the process-wide console.
    /// </summary>
    public static async Task<int> RunAsync(
        string probe,
        string outPath,
        string sidecarDirectory,
        Func<Task<int>> body,
        Func<string> partialRecord,
        Func<(decimal Spent, decimal? Assumed)> spend,
        CancellationToken userCancellation,
        Action? onAbort = null,
        TextWriter? console = null)
    {
        var output = console ?? Console.Out;
        try
        {
            return await body();
        }
        catch (OperationCanceledException) when (userCancellation.IsCancellationRequested)
        {
            Abort(probe, outPath, sidecarDirectory, "interrupted", "INTERRUPTED", partialRecord, spend, onAbort, output);
            return InterruptedExitCode;
        }
        catch (Exception ex)
        {
            var type = ex.GetType().Name;
            Abort(probe, outPath, sidecarDirectory, $"crashed ({type})", $"CRASHED ({type})", partialRecord, spend, onAbort, output);
            return CrashedExitCode;
        }
    }

    /// <summary>
    /// Writes one sidecar and returns the path it was written to. Refuses a path equal to <paramref name="outPath"/>
    /// (InvalidOperationException) before anything is written; the file is created through a <c>.tmp</c> file and a move
    /// that never overwrites, and a name already taken gets a <c>-2</c>, <c>-3</c> suffix.
    /// </summary>
    internal static string WriteSidecar(
        string sidecarPath,
        string outPath,
        string probe,
        string note,
        (decimal Spent, decimal? Assumed) spend,
        string partial)
    {
        var outFull = Path.GetFullPath(outPath);
        var sidecarFull = Path.GetFullPath(sidecarPath);
        if (string.Equals(sidecarFull, outFull, StringComparison.Ordinal))
        {
            throw new InvalidOperationException("the sidecar path equals the probe's --out path");
        }

        var text = new StringBuilder();
        text.Append($"# {probe} probe: {note}\n\n");
        text.Append($"- Spend so far: US${Amount(spend.Spent)}\n");
        if (spend.Assumed is { } assumed)
        {
            text.Append($"- Assumed (calls that may have been billed without a known cost): US${Amount(assumed)}\n");
        }

        text.Append("\nShapes, counts, status codes and parse outcomes only: no key, prompt, tool result or model text.\n\n");
        text.Append(partial.Replace("\r\n", "\n", StringComparison.Ordinal));
        if (!partial.EndsWith('\n'))
        {
            text.Append('\n');
        }

        Directory.CreateDirectory(Path.GetDirectoryName(sidecarFull)!);
        var stem = Path.Combine(Path.GetDirectoryName(sidecarFull)!, Path.GetFileNameWithoutExtension(sidecarFull));
        var extension = Path.GetExtension(sidecarFull);
        for (var n = 1; ; n++)
        {
            var candidate = n == 1 ? sidecarFull : $"{stem}-{n}{extension}";
            if (File.Exists(candidate) || string.Equals(candidate, outFull, StringComparison.Ordinal))
            {
                continue;
            }

            var tmp = candidate + ".tmp";
            File.WriteAllText(tmp, text.ToString(), new UTF8Encoding(false));
            try
            {
                File.Move(tmp, candidate, overwrite: false);
            }
            catch (IOException) when (File.Exists(candidate))
            {
                File.Delete(tmp);
                continue;
            }

            return candidate;
        }
    }

    private static void Abort(
        string probe,
        string outPath,
        string sidecarDirectory,
        string note,
        string label,
        Func<string> partialRecord,
        Func<(decimal Spent, decimal? Assumed)> spend,
        Action? onAbort,
        TextWriter console)
    {
        try
        {
            onAbort?.Invoke();
        }
        catch (Exception)
        {
            // Cleanup is best effort: the spend record matters more than a leftover temporary file.
        }

        (decimal Spent, decimal? Assumed) amounts;
        try
        {
            amounts = spend();
        }
        catch (Exception)
        {
            amounts = (0m, null);
        }

        var spendText = $"spend so far US${Amount(amounts.Spent, 4)}"
            + (amounts.Assumed is { } assumed ? $" plus assumed US${Amount(assumed, 4)}" : string.Empty);

        string partial;
        try
        {
            partial = partialRecord();
        }
        catch (Exception ex)
        {
            partial = $"partial record unavailable ({ex.GetType().Name})\n";
        }

        try
        {
            var stamp = DateTime.UtcNow.ToString("yyyyMMdd'T'HHmmss'Z'", CultureInfo.InvariantCulture);
            var path = WriteSidecar(Path.Combine(sidecarDirectory, $"{probe}-{stamp}.md"), outPath, probe, note, amounts, partial);
            console.WriteLine($"{label}: {spendText}; partial record at {path}");
        }
        catch (Exception ex)
        {
            console.WriteLine($"{label}: {spendText}; partial record not written ({ex.GetType().Name})");
        }
    }

    private static string Amount(decimal value, int decimals = 8) =>
        value.ToString("F" + decimals.ToString(CultureInfo.InvariantCulture), CultureInfo.InvariantCulture);
}
