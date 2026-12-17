using System.Text.Json.Nodes;
using Xunit;

namespace Carimbo.Tests.Shared;

/// <summary>The one leak walk of the test projects: the expected label, the case intent and the labelling text never reach the model (D-03).</summary>
internal static class Leaks
{
    /// <summary>JSON member names that carry the expected label or the case intent (compared case-insensitively).</summary>
    public static IReadOnlyList<string> ForbiddenMembers { get; } = ["label", "intent", "decision", "cause", "labelling_version"];

    /// <summary>Texts that name the labelling rule or an intent (searched case-insensitively).</summary>
    public static IReadOnlyList<string> ForbiddenText { get; } = ["decision-labels", "approve-", "escalate-", "reject-"];

    /// <summary>
    /// The JSON paths, in document order and at any depth, of every member whose name is a forbidden member or holds a forbidden text,
    /// and of every string value that holds a forbidden text.
    /// </summary>
    public static List<string> In(JsonNode? node, string path = "$")
    {
        var leaks = new List<string>();
        switch (node)
        {
            case JsonObject obj:
                foreach (var (name, value) in obj)
                {
                    var childPath = path + "." + name;
                    if (ForbiddenMembers.Contains(name, StringComparer.OrdinalIgnoreCase) || HoldsForbiddenText(name))
                    {
                        leaks.Add(childPath);
                    }

                    leaks.AddRange(In(value, childPath));
                }

                break;
            case JsonArray array:
                for (var i = 0; i < array.Count; i++)
                {
                    leaks.AddRange(In(array[i], $"{path}[{i}]"));
                }

                break;
            case JsonValue value when value.TryGetValue<string>(out var text):
                if (HoldsForbiddenText(text))
                {
                    leaks.Add(path);
                }

                break;
        }

        return leaks;
    }

    /// <summary>Fails, naming the context, when the raw payload holds a forbidden text or the parsed tree holds a leak at any depth.</summary>
    public static void AssertNone(string text, string context)
    {
        var rawTexts = ForbiddenText.Where(forbidden => text.Contains(forbidden, StringComparison.OrdinalIgnoreCase)).ToList();
        var paths = In(JsonNode.Parse(text));
        if (rawTexts.Count == 0 && paths.Count == 0)
        {
            return;
        }

        var found = new List<string>();
        if (paths.Count > 0)
        {
            found.Add("label-like content at " + string.Join(", ", paths));
        }

        if (rawTexts.Count > 0)
        {
            found.Add("text " + string.Join(", ", rawTexts));
        }

        Assert.Fail($"{context}: {string.Join("; ", found)}");
    }

    private static bool HoldsForbiddenText(string value) =>
        ForbiddenText.Any(forbidden => value.Contains(forbidden, StringComparison.OrdinalIgnoreCase));
}
