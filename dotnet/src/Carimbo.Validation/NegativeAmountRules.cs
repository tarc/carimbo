using Carimbo.Domain;

namespace Carimbo.Validation;

/// <summary>
/// Flags every negative money amount on the invoice (Phase 1 IN-05, CONTEXT D-11). <c>Patterns.Money</c>
/// accepts a leading minus on the wire, and no amount on a DANFE is negative, so the schema stays as it is
/// and the validator reports it. Sixteen field paths per element: four per item, the eleven totals and the
/// installment amount. The rule runs last, so a list without a negative amount is what it was before.
/// </summary>
internal static class NegativeAmountRules
{
    private const string Expected = "0.00 or more";

    /// <summary>
    /// Adds one <see cref="RuleIds.AMOUNT_NEGATIVE"/> error per amount below zero: items by ascending index
    /// (<c>total</c>, <c>icms_base</c>, <c>icms_amount</c>, <c>ipi_amount</c>), then the totals in declared
    /// order, then the installments by ascending index. <c>-0.00</c> is zero and passes.
    /// </summary>
    public static void Append(Invoice invoice, List<ValidationFinding> findings)
    {
        for (var i = 0; i < invoice.Items.Count; i++)
        {
            var item = invoice.Items[i];
            var path = $"items[{i}]";
            Check(findings, path + ".total", item.Total);
            Check(findings, path + ".icms_base", item.IcmsBase);
            Check(findings, path + ".icms_amount", item.IcmsAmount);
            Check(findings, path + ".ipi_amount", item.IpiAmount);
        }

        var totals = invoice.Totals;
        Check(findings, "totals.icms_base", totals.IcmsBase);
        Check(findings, "totals.icms_amount", totals.IcmsAmount);
        Check(findings, "totals.icms_st_base", totals.IcmsStBase);
        Check(findings, "totals.icms_st_amount", totals.IcmsStAmount);
        Check(findings, "totals.products_total", totals.ProductsTotal);
        Check(findings, "totals.freight", totals.Freight);
        Check(findings, "totals.insurance", totals.Insurance);
        Check(findings, "totals.discount", totals.Discount);
        Check(findings, "totals.other_expenses", totals.OtherExpenses);
        Check(findings, "totals.ipi_amount", totals.IpiAmount);
        Check(findings, "totals.invoice_total", totals.InvoiceTotal);

        for (var j = 0; j < invoice.Installments.Count; j++)
        {
            Check(findings, $"installments[{j}].amount", invoice.Installments[j].Amount);
        }
    }

    private static void Check(List<ValidationFinding> findings, string path, Money amount)
    {
        if (amount.Amount < 0m)
        {
            findings.Add(Finding.Error(path, RuleIds.AMOUNT_NEGATIVE, Expected, Finding.Amount(amount.Amount)));
        }
    }
}
