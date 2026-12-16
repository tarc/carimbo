using System.Text.Json;
using Xunit;

namespace Carimbo.Domain.Tests;

/// <summary><see cref="Wire.EnumName{T}"/>: the one function that spells a defined enum value as its wire name.</summary>
public class WireEnumNameTests
{
    [Fact]
    public void A_defined_value_is_spelled_as_the_wire_name_the_strict_converter_writes()
    {
        Assert.Equal("approve", Wire.EnumName(DecisionOutcome.Approve));
        Assert.Equal(
            JsonSerializer.Serialize(DecisionCause.OverLimit, Wire.Options).Trim('"'),
            Wire.EnumName(DecisionCause.OverLimit));
        Assert.Equal(
            JsonSerializer.Serialize(TaxIdKind.Cnpj, Wire.Options).Trim('"'),
            Wire.EnumName(TaxIdKind.Cnpj));
    }

    [Fact]
    public void An_undefined_value_throws_ArgumentOutOfRangeException()
    {
        var undefined = (DecisionOutcome)int.MaxValue;
        Assert.Throws<ArgumentOutOfRangeException>(() => Wire.EnumName(undefined));
    }

    [Fact]
    public void An_aliased_enum_throws_InvalidOperationException_not_TypeInitializationException()
    {
        Assert.Throws<InvalidOperationException>(() => Wire.EnumName(DomainTests.AliasedForTest.First));
    }

    [Fact]
    public void A_flags_enum_throws_InvalidOperationException_not_TypeInitializationException()
    {
        Assert.Throws<InvalidOperationException>(() => Wire.EnumName(DomainTests.FlagsForTest.A));
    }
}
