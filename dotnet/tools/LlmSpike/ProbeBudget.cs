/// <summary>
/// The model probe's budget (WR-05). <see cref="Spent"/> is what answered, priced calls cost. <see cref="Assumed"/> is
/// <c>reserve</c> for every call that may have been billed without a known cost: an answered call whose model is
/// unpriced, and a failure that is not a provider rejection with a 4xx status (a timeout, a dropped connection, a
/// 408, a 499 or a 5xx may already have been billed). The next call is sent only while both, plus one more reserve, fit in the limit.
/// </summary>
internal sealed class ProbeBudget(decimal limit, decimal reserve)
{
    public decimal Limit { get; } = limit;

    public decimal Spent { get; private set; }

    public decimal Assumed { get; private set; }

    public decimal Committed => Spent + Assumed;

    public bool CanSend => Committed + reserve <= Limit;

    public bool Within => Committed <= Limit;

    /// <summary>A call that returned a response; a null cost means the model is unpriced, so the reserve is assumed.</summary>
    public void Answered(decimal? cost)
    {
        if (cost is { } known)
        {
            Spent += known;
        }
        else
        {
            Assumed += reserve;
        }
    }

    /// <summary>
    /// A call that produced no response. A known 4xx status other than 408 and 499 on a call of one HTTP attempt was
    /// rejected before generation and costs nothing; after a retry an earlier attempt may have been billed (WR-06).
    /// </summary>
    public void Failed(int? httpStatus, int httpAttempts = 1)
    {
        if (httpAttempts != 1 || httpStatus is not (>= 400 and < 500) or 408 or 499)
        {
            Assumed += reserve;
        }
    }
}
