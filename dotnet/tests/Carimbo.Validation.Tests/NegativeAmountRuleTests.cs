using System.Text.Json.Nodes;
using Carimbo.Domain;
using Carimbo.Validation;
using Xunit;

namespace Carimbo.Validation.Tests;

/// <summary>
/// The AMOUNT_NEGATIVE rule (Phase 1 IN-05, CONTEXT D-11): every money amount below zero, on exactly the
/// sixteen field paths per element, after every other finding.
/// </summary>
public class NegativeAmountRuleTests
{
    private static readonly string[] AllPaths =
    [
        "items[0].total",
        "items[0].icms_base",
        "items[0].icms_amount",
        "items[0].ipi_amount",
        "totals.icms_base",
        "totals.icms_amount",
        "totals.icms_st_base",
        "totals.icms_st_amount",
        "totals.products_total",
        "totals.freight",
        "totals.insurance",
        "totals.discount",
        "totals.other_expenses",
        "totals.ipi_amount",
        "totals.invoice_total",
        "installments[0].amount",
    ];

    public static TheoryData<string> MoneyPaths => [.. AllPaths];

    // Sets the value at a path such as "items[1].total" or "totals.freight" in the fixture's JSON.
    private static void Set(JsonObject root, string path, string value)
    {
        var dot = path.LastIndexOf('.');
        var parent = (JsonNode)root;
        foreach (var segment in path[..dot].Split('.'))
        {
            var bracket = segment.IndexOf('[');
            if (bracket < 0)
            {
                parent = parent[segment]!;
                continue;
            }

            var index = int.Parse(segment[(bracket + 1)..^1], System.Globalization.CultureInfo.InvariantCulture);
            parent = parent[segment[..bracket]]![index]!;
        }

        parent[path[(dot + 1)..]] = value;
    }

    private static List<ValidationFinding> Negatives(Invoice invoice) =>
        [.. RepoFiles.Validate(invoice).Where(finding => finding.RuleId == RuleIds.AMOUNT_NEGATIVE)];

    [Fact]
    public void A_valid_invoice_has_no_negative_amount_finding()
    {
        Assert.Empty(Negatives(RepoFiles.LoadValidInvoice()));
    }

    [Fact]
    public void The_theory_covers_sixteen_distinct_paths()
    {
        Assert.Equal(16, AllPaths.Length);
        Assert.Equal(16, AllPaths.Distinct().Count());
    }

    [Theory]
    [MemberData(nameof(MoneyPaths))]
    public void A_negative_amount_on_one_path_gives_one_finding_on_that_path(string path)
    {
        var invoice = RepoFiles.MutateValidInvoice(node => Set(node, path, "-0.01"));

        var finding = Assert.Single(Negatives(invoice));

        Assert.Equal(path, finding.Field);
        Assert.Equal(FindingSeverity.Error, finding.Severity);
        Assert.Equal("0.00 or more", finding.Expected);
        Assert.Equal("-0.01", finding.Actual);
    }

    [Fact]
    public void The_path_index_comes_from_the_element()
    {
        var invoice = RepoFiles.MutateValidInvoice(node => Set(node, "installments[1].amount", "-0.01"));
        Assert.Equal("installments[1].amount", Assert.Single(Negatives(invoice)).Field);

        var item = RepoFiles.MutateValidInvoice(node => Set(node, "items[1].ipi_amount", "-0.01"));
        Assert.Equal("items[1].ipi_amount", Assert.Single(Negatives(item)).Field);
    }

    [Theory]
    [InlineData("0.00")]
    [InlineData("-0.00")]
    public void Zero_is_not_negative(string zero)
    {
        var invoice = RepoFiles.MutateValidInvoice(node =>
        {
            Set(node, "totals.freight", zero);
            Set(node, "totals.insurance", zero);
            Set(node, "installments[0].amount", zero);
        });

        Assert.Empty(Negatives(invoice));
    }

    [Fact]
    public void Negative_amounts_come_last_in_items_totals_installments_order()
    {
        var invoice = RepoFiles.MutateValidInvoice(node =>
        {
            // Listed out of order on purpose: the report order is the rule's, not the mutation's.
            Set(node, "installments[1].amount", "-1.00");
            Set(node, "totals.invoice_total", "-5.00");
            Set(node, "totals.freight", "-2.00");
            Set(node, "items[1].total", "-3.00");
            Set(node, "items[0].icms_amount", "-4.00");
        });

        var findings = RepoFiles.Validate(invoice);
        var firstNegative = findings.ToList().FindIndex(finding => finding.RuleId == RuleIds.AMOUNT_NEGATIVE);
        var lastOther = findings.ToList().FindLastIndex(finding => finding.RuleId != RuleIds.AMOUNT_NEGATIVE);

        Assert.True(lastOther >= 0, "the mutations also trip arithmetic rules, which must come first");
        Assert.True(firstNegative > lastOther);
        Assert.Equal(
            [
                "items[0].icms_amount",
                "items[1].total",
                "totals.freight",
                "totals.invoice_total",
                "installments[1].amount",
            ],
            findings.Where(finding => finding.RuleId == RuleIds.AMOUNT_NEGATIVE).Select(finding => finding.Field).ToArray());
    }
}
