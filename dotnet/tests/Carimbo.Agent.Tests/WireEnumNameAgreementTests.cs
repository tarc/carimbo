using System.Reflection;
using System.Text.Json;
using Carimbo.Domain;
using Carimbo.Extraction;
using Carimbo.Llm;
using Carimbo.Validation;
using Xunit;

namespace Carimbo.Agent.Tests;

/// <summary>
/// <see cref="Wire.EnumName{T}"/> against <see cref="Wire.Options"/> serialization, for every defined
/// value of every public enum of the assemblies whose enums reach the wire, a span tag or a label. The
/// serializer is the independent oracle, and the types are found by reflection so a new enum is covered
/// without a test edit (D-02).
/// </summary>
public class WireEnumNameAgreementTests
{
    private static readonly Assembly[] Assemblies =
    [
        typeof(Wire).Assembly,
        typeof(AgentStatus).Assembly,
        typeof(AttemptKind).Assembly,
        typeof(FindingSeverity).Assembly,
        typeof(LlmStopReason).Assembly,
    ];

    private static readonly MethodInfo EnumNameDefinition =
        typeof(Wire).GetMethod(nameof(Wire.EnumName))!;

    private static List<Type> PublicEnums() =>
        [.. Assemblies.SelectMany(assembly => assembly.GetExportedTypes()).Where(type => type.IsEnum).Distinct()];

    [Fact]
    public void The_five_assemblies_hold_at_least_sixteen_public_enums()
    {
        var enums = PublicEnums();
        Assert.True(enums.Count >= 16, $"expected at least 16 public enums, found {enums.Count}");
        Assert.Contains(typeof(DecisionOutcome), enums);
        Assert.Contains(typeof(AgentDecidedBy), enums);
        Assert.Contains(typeof(LlmFailureKind), enums);
    }

    [Fact]
    public void EnumName_equals_the_Wire_Options_serialization_for_every_defined_value_of_every_public_enum()
    {
        foreach (var enumType in PublicEnums())
        {
            var method = EnumNameDefinition.MakeGenericMethod(enumType);
            foreach (var value in Enum.GetValues(enumType))
            {
                var expected = JsonSerializer.Serialize(value, enumType, Wire.Options);
                var actual = (string)method.Invoke(null, [value])!;
                Assert.Equal(expected, $"\"{actual}\"");
            }
        }
    }
}
