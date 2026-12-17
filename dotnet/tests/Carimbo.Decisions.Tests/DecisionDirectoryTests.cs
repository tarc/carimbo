using System.Text;
using DecisionCases;
using Xunit;

namespace Carimbo.Decisions.Tests;

/// <summary>The decision-case generator's write mode removes only what it owns and lists the rest (D-06, IN-05); always a temporary directory, never data/decision.</summary>
public sealed class DecisionDirectoryTests : IDisposable
{
    private static readonly UTF8Encoding Utf8 = new(encoderShouldEmitUTF8Identifier: false);

    private readonly string directory = Path.Combine(Path.GetTempPath(), "carimbo-decision-directory-" + Guid.NewGuid().ToString("N"));

    public DecisionDirectoryTests() => Directory.CreateDirectory(directory);

    public void Dispose() => Directory.Delete(directory, recursive: true);

    private static Dictionary<string, byte[]> Outputs() => new(StringComparer.Ordinal)
    {
        ["cases/dc-001.json"] = Utf8.GetBytes("{\"case\":1}\n"),
        ["expected.json"] = Utf8.GetBytes("{\"expected\":1}\n"),
        ["manifest.json"] = Utf8.GetBytes("{\"manifest\":1}\n"),
        ["policy.json"] = Utf8.GetBytes("{\"policy\":1}\n"),
    };

    private void Put(string relativePath, string content)
    {
        var path = Path.Combine(directory, relativePath);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllBytes(path, Utf8.GetBytes(content));
    }

    private string Read(string relativePath) => File.ReadAllText(Path.Combine(directory, relativePath));

    private bool Exists(string relativePath) => File.Exists(Path.Combine(directory, relativePath));

    [Fact]
    public void Write_keeps_a_stray_file_removes_a_stale_case_and_lists_what_it_kept()
    {
        Put("cases/dc-999.json", "stale");
        Put("README.md", "a person wrote this");
        Put("cases/notes.txt", "scratch");
        var outputs = Outputs();
        var log = new StringWriter();

        var kept = DecisionDirectory.Write(directory, outputs, log);

        foreach (var (relativePath, bytes) in outputs)
        {
            Assert.Equal(bytes, File.ReadAllBytes(Path.Combine(directory, relativePath)));
        }

        Assert.False(Exists("cases/dc-999.json"));
        Assert.True(Exists("README.md"));
        Assert.True(Exists("cases/notes.txt"));
        Assert.Equal("a person wrote this", Read("README.md"));
        Assert.Equal("scratch", Read("cases/notes.txt"));
        Assert.Equal(["README.md", "cases/notes.txt"], kept);
        var lines = log.ToString().Split('\n', StringSplitOptions.RemoveEmptyEntries);
        Assert.Equal(
            [
                "wrote data/decision/cases/dc-001.json",
                "wrote data/decision/expected.json",
                "wrote data/decision/manifest.json",
                "wrote data/decision/policy.json",
                "kept (not generated): data/decision/README.md",
                "removed data/decision/cases/dc-999.json",
                "kept (not generated): data/decision/cases/notes.txt",
            ],
            lines);
        Assert.EndsWith("\n", log.ToString());
        Assert.DoesNotContain("\r", log.ToString());
    }

    [Theory]
    [InlineData("manifest.json")]
    [InlineData("policy.json")]
    [InlineData("expected.json")]
    public void Write_removes_a_stale_copy_of_each_known_top_level_file(string name)
    {
        Put(name, "stale");
        var outputs = Outputs();
        outputs.Remove(name);

        var kept = DecisionDirectory.Write(directory, outputs, new StringWriter());

        Assert.False(Exists(name));
        Assert.Empty(kept);
    }

    [Fact]
    public void Write_keeps_a_json_file_in_a_subfolder_of_cases()
    {
        Put("cases/old/x.json", "{}");

        var kept = DecisionDirectory.Write(directory, Outputs(), new StringWriter());

        Assert.True(Exists("cases/old/x.json"));
        Assert.Equal("{}", Read("cases/old/x.json"));
        Assert.Equal(["cases/old/x.json"], kept);
    }

    [Fact]
    public void Check_of_a_matching_directory_finds_nothing()
    {
        DecisionDirectory.Write(directory, Outputs(), new StringWriter());

        var (stale, extra) = DecisionDirectory.Check(directory, Outputs());

        Assert.Empty(stale);
        Assert.Empty(extra);
    }

    [Fact]
    public void Check_calls_a_missing_or_different_output_and_an_owned_leftover_stale_and_a_kept_file_extra()
    {
        DecisionDirectory.Write(directory, Outputs(), new StringWriter());
        Put("policy.json", "changed");
        File.Delete(Path.Combine(directory, "manifest.json"));
        Put("cases/dc-999.json", "leftover");
        Put("README.md", "a person wrote this");
        Put("cases/old/x.json", "{}");

        var (stale, extra) = DecisionDirectory.Check(directory, Outputs());

        Assert.Equal(["manifest.json", "policy.json", "cases/dc-999.json"], stale);
        Assert.Equal(["README.md", "cases/old/x.json"], extra);
    }

    [Fact]
    public void A_file_Check_calls_extra_is_still_there_after_write_mode_and_is_still_extra()
    {
        Put("README.md", "a person wrote this");
        DecisionDirectory.Write(directory, Outputs(), new StringWriter());

        var (stale, extra) = DecisionDirectory.Check(directory, Outputs());

        Assert.Empty(stale);
        Assert.Equal(["README.md"], extra);
    }
}
