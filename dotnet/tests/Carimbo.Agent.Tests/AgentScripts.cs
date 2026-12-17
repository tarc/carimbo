using Carimbo.Agent.Tests;

namespace Carimbo.Tests.Shared;

/// <summary>The Agent-only part of the shared scripted fixtures: it returns the Agent-only <see cref="ScriptedGateway"/>.</summary>
internal static partial class Scripts
{
    /// <summary>A model that must never be called: any request fails the test.</summary>
    public static ScriptedGateway Never() =>
        new((_, _) => throw new InvalidOperationException("The model must not be called."));
}
