using System.Text.Json.Nodes;
using Carimbo.Llm;
using Xunit;

namespace Carimbo.Api.Tests;

/// <summary>
/// A replayed answer names the pricing table that priced it (the version stored in the cache entry), not the
/// host's current one; a case priced under several tables says so with a <c>mixed:</c> value, and an unpriced
/// answer names no table at all (DEBT-11, Phase 3 WR-04).
/// </summary>
public class PricingVersionReplayTests
{
    internal const string OlderVersion = "anthropic-2026-10-04";

    private static string CurrentVersion => LlmPricingTable.LoadEmbedded().Version;

    [Fact]
    public async Task A_replayed_extraction_priced_under_another_table_reports_that_table()
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-pricing-version-");
        try
        {
            var calls = new EvalEndpointTests.Counter();
            await PostOnceAsync(directory, calls);
            RewriteEntries(directory, entry => entry["response"]!["cost"]!["pricing_version"] = OlderVersion);

            await using var host = await EvalEndpointTests.TestHost.StartAsync(
                "Development",
                EvalEndpointTests.Key,
                EvalEndpointTests.CountingGateway(calls),
                EvalEndpointTests.CacheConfig(directory.FullName, "read_write"));
            var json = await EvalEndpointTests.ReadJsonAsync(
                await host.PostAsync(EvalEndpointTests.Body(), EvalEndpointTests.Key));

            Assert.Equal(1, calls.Value);
            Assert.Equal(OlderVersion, (string?)json["effective"]!["pricing_version"]);
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    [Fact]
    public async Task A_fresh_host_without_a_cache_reports_the_current_table()
    {
        await using var host = await EvalEndpointTests.TestHost.StartAsync(
            "Development",
            EvalEndpointTests.Key,
            EvalEndpointTests.CountingGateway(new EvalEndpointTests.Counter()));

        var json = await EvalEndpointTests.ReadJsonAsync(
            await host.PostAsync(EvalEndpointTests.Body(), EvalEndpointTests.Key));

        Assert.Equal(CurrentVersion, (string?)json["effective"]!["pricing_version"]);
    }

    [Fact]
    public async Task A_case_whose_attempts_were_priced_under_two_tables_reports_the_mixed_value()
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-pricing-mixed-");
        try
        {
            var wrong = EvalEndpointTests.ValidInvoiceJson(invoice => invoice["totals"]!["invoice_total"] = "156.00");
            var right = EvalEndpointTests.ValidInvoiceJson();
            var calls = new EvalEndpointTests.Counter();
            var gateway = new EvalEndpointTests.ScriptedGateway(request =>
            {
                Interlocked.Increment(ref calls.Value);
                return Task.FromResult(EvalEndpointTests.Response(
                    request.FollowUps.Count == 0 ? wrong : right, model: "claude-haiku-4-5"));
            });
            var config = EvalEndpointTests.CacheConfig(directory.FullName, "read_write");

            await using (var first = await EvalEndpointTests.TestHost.StartAsync(
                "Development", EvalEndpointTests.Key, gateway, config))
            {
                var recorded = await EvalEndpointTests.ReadJsonAsync(
                    await first.PostAsync(EvalEndpointTests.Body(), EvalEndpointTests.Key));
                Assert.Equal(2, recorded["attempts"]!.AsArray().Count);
                Assert.Equal(CurrentVersion, (string?)recorded["effective"]!["pricing_version"]);
            }

            // Only the first attempt's entry (the one holding the wrong answer) moves to the older table.
            var rewritten = RewriteEntries(
                directory,
                entry =>
                {
                    if ((string?)entry["response"]!["text"] == wrong)
                    {
                        entry["response"]!["cost"]!["pricing_version"] = OlderVersion;
                        return true;
                    }

                    return false;
                });
            Assert.Equal(1, rewritten);

            await using var second = await EvalEndpointTests.TestHost.StartAsync(
                "Development", EvalEndpointTests.Key, gateway, config);
            var json = await EvalEndpointTests.ReadJsonAsync(
                await second.PostAsync(EvalEndpointTests.Body(), EvalEndpointTests.Key));

            Assert.Equal(2, calls.Value);
            Assert.Equal(2, json["attempts"]!.AsArray().Count);
            Assert.Equal(
                $"mixed:{OlderVersion},{CurrentVersion}",
                (string?)json["effective"]!["pricing_version"]);
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    [Fact]
    public async Task A_replayed_unpriced_only_entry_under_another_table_reports_the_host_table()
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-pricing-unpriced-");
        try
        {
            var calls = new EvalEndpointTests.Counter();
            await PostOnceAsync(directory, calls);
            RewriteEntries(
                directory,
                entry =>
                {
                    var cost = entry["response"]!["cost"]!.AsObject();
                    cost["amount_usd"] = null;
                    cost["pricing_version"] = OlderVersion;
                });

            await using var host = await EvalEndpointTests.TestHost.StartAsync(
                "Development",
                EvalEndpointTests.Key,
                EvalEndpointTests.CountingGateway(calls),
                EvalEndpointTests.CacheConfig(directory.FullName, "read_write"));
            var json = await EvalEndpointTests.ReadJsonAsync(
                await host.PostAsync(EvalEndpointTests.Body(), EvalEndpointTests.Key));

            Assert.Equal(1, calls.Value);
            Assert.Null(json["attempts"]![0]!["cost_usd"]);
            Assert.Equal(CurrentVersion, (string?)json["effective"]!["pricing_version"]);
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    [Fact]
    public async Task A_replayed_decision_priced_under_another_table_reports_that_table()
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-pricing-decision-");
        try
        {
            await PostDecisionAsync(directory);
            RewriteEntries(directory, entry => entry["response"]!["cost"]!["pricing_version"] = OlderVersion);

            var json = await PostDecisionAsync(directory);

            Assert.Equal(2, json["steps"]!.AsArray().Count);
            Assert.Equal(OlderVersion, (string?)json["effective"]!["pricing_version"]);
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    [Fact]
    public async Task A_decision_whose_steps_were_priced_under_two_tables_reports_the_mixed_value()
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-pricing-decision-mixed-");
        try
        {
            await PostDecisionAsync(directory);

            // Only the tool-use step (it has no text) moves to the older table.
            var rewritten = RewriteEntries(
                directory,
                entry =>
                {
                    if (string.IsNullOrEmpty((string?)entry["response"]!["text"]))
                    {
                        entry["response"]!["cost"]!["pricing_version"] = OlderVersion;
                        return true;
                    }

                    return false;
                });
            Assert.Equal(1, rewritten);

            var json = await PostDecisionAsync(directory);

            Assert.Equal(
                $"mixed:{OlderVersion},{CurrentVersion}",
                (string?)json["effective"]!["pricing_version"]);
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    [Fact]
    public async Task A_replayed_unpriced_only_decision_under_another_table_reports_the_host_table()
    {
        var directory = Directory.CreateTempSubdirectory("carimbo-pricing-decision-unpriced-");
        try
        {
            await PostDecisionAsync(directory);
            RewriteEntries(
                directory,
                entry =>
                {
                    var cost = entry["response"]!["cost"]!.AsObject();
                    cost["amount_usd"] = null;
                    cost["pricing_version"] = OlderVersion;
                });

            var json = await PostDecisionAsync(directory);

            Assert.Null(json["cost_usd"]);
            Assert.Equal(CurrentVersion, (string?)json["effective"]!["pricing_version"]);
        }
        finally
        {
            directory.Delete(recursive: true);
        }
    }

    /// <summary>Posts dc-001 to a fresh decision host that shares <paramref name="directory"/> as its read_write cache.</summary>
    private static async Task<JsonNode> PostDecisionAsync(DirectoryInfo directory)
    {
        await using var tools = await DecisionEndpointTests.InProcessTools.StartAsync();
        await using var host = await DecisionEndpointTests.DecisionHost.StartAsync(
            "Development",
            EvalEndpointTests.Key,
            DecisionEndpointTests.Dc001Model(),
            tools,
            EvalEndpointTests.CacheConfig(directory.FullName, "read_write"));
        return await EvalEndpointTests.ReadJsonAsync(
            await host.PostToAsync(
                DecisionEndpointTests.Route,
                DecisionEndpointTests.DecisionBody("dc-001"),
                EvalEndpointTests.Key));
    }

    private static async Task PostOnceAsync(DirectoryInfo directory, EvalEndpointTests.Counter calls)
    {
        await using var host = await EvalEndpointTests.TestHost.StartAsync(
            "Development",
            EvalEndpointTests.Key,
            EvalEndpointTests.CountingGateway(calls),
            EvalEndpointTests.CacheConfig(directory.FullName, "read_write"));
        var json = await EvalEndpointTests.ReadJsonAsync(
            await host.PostAsync(EvalEndpointTests.Body(), EvalEndpointTests.Key));
        Assert.Equal(CurrentVersion, (string?)json["effective"]!["pricing_version"]);
    }

    /// <summary>Rewrites every stored entry in place; returns how many <paramref name="edit"/> reported a change.</summary>
    internal static int RewriteEntries(DirectoryInfo directory, Action<JsonObject> edit) =>
        RewriteEntries(directory, entry =>
        {
            edit(entry);
            return true;
        });

    internal static int RewriteEntries(DirectoryInfo directory, Func<JsonObject, bool> edit)
    {
        var changed = 0;
        foreach (var file in directory.GetFiles("*.json"))
        {
            var entry = JsonNode.Parse(File.ReadAllText(file.FullName))!.AsObject();
            if (edit(entry))
            {
                File.WriteAllText(file.FullName, entry.ToJsonString() + "\n");
                changed++;
            }
        }

        return changed;
    }
}
