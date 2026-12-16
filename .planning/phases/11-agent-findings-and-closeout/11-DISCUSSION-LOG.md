# Phase 11: Agent findings and closeout - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-16
**Phase:** 11-agent-findings-and-closeout
**Areas discussed:** Refactor reach, Agent guards, Live-probe evidence, Closeout proof

Clear-cut findings presented as taking the review's own fix (not discussed): IN-01, IN-02, IN-07, IN-08, IN-11, IN-12, IN-13, IN-14, IN-15, IN-17. IN-18 was also treated as clear-cut once the check showed `decision_projection` does not read `counts`.

---

## Refactor reach

**IN-10: how far should Phase 11 go?**

| Option | Description | Selected |
|--------|-------------|----------|
| Linked files | One Repo.cs and one scripted-fixture file under dotnet/tests/Shared, linked with `<Compile Include … Link>` (ProbeBudget.cs precedent); other inline finders left alone | ✓ |
| Shared test project | New Carimbo.TestSupport library referenced by every test project; all ~17 root finders and fixtures moved | |
| Won't-fix | Test-only duplication, pinned by tests | |

**IN-04: which sites switch to Wire.EnumName<T>?**

| Option | Description | Selected |
|--------|-------------|----------|
| Every enum-to-wire site | The 4 named plus 5 inline in EvalEndpoint.cs, with an agreement test; golden byte-identical | ✓ |
| Only the 4 named sites | Close exactly what the review names | |

**IN-09:** no question asked. Claude reported that the committed decision cases carry no intent words, and proposed the shared `Leaks` helper in the D-01 folder. The user accepted by moving on.

---

## Agent guards

**IN-06: what should the tool-set gate require?**

| Option | Description | Selected |
|--------|-------------|----------|
| Exactly the four | Names equal CaseToolCatalog.Names; protocol_error otherwise | ✓ |
| All four present, extras allowed | Superset accepted | |

**IN-16: tying the decision timeout to Agent:MaxSteps**

| Option | Description | Selected |
|--------|-------------|----------|
| Cover the ceiling | timeout_s 9000 (10 × 3 × 300), with a test pinning the .NET constants | ✓ |
| Host reports its max_steps | Runner reads it from the host (endpoint change) | |
| Document only | Note in D-36/AGENTS.md | |

**Notes:** after the discussion Claude found that `Llm:Anthropic:MaxRetries` (up to 5) and `TimeoutSeconds` (unbounded) are also configurable. CONTEXT D-05 therefore records that 9000 s covers the step ceiling at the default retries and timeout only.

**IN-05: CaseStore.Exists and the generator's deletion**

| Option | Description | Selected |
|--------|-------------|----------|
| Remove Exists, narrow deletion | Delete Exists; delete only stale cases/*.json and the 3 known files, list others | ✓ |
| Use Exists, narrow deletion | Endpoint calls Exists for an early 404 | |
| Remove Exists, keep deletion | Generator part won't-fix | |

---

## Live-probe evidence

**IN-03: keeping paid evidence from an interrupted or crashed probe**

| Option | Description | Selected |
|--------|-------------|----------|
| Sidecar file, all four | Partial record to a git-ignored sidecar, never over docs/spikes; shared helper; offline tests | ✓ |
| Sidecar file, AgentProbe only | Only the named probe | |
| Won't-fix | No live probe runs in v1.1 | |

**Notes:** the user accepted leaving the sidecar path to planning (git-ignored), with a non-zero exit on interrupt or crash.

---

## Closeout proof

**Should Phase 11 add a decision record?**

| Option | Description | Selected |
|--------|-------------|----------|
| D-72 for the agent findings | "Agent findings (refines D-35 and D-36)"; docs range to D-72 | ✓ |
| D-72 plus the milestone closeout | Same, plus a v1.1-wide totals section | |
| No new record | Reasons in ledger and README only | |

**What proof that no live recipe ran?**

| Option | Description | Selected |
|--------|-------------|----------|
| Add machine checks | gh run list for live-eval.yml after v1.0; git diff v1.0 -- docs/spikes; summaries; README | ✓ |
| Summaries and README only | Literal criterion | |

**README wrap-up**

| Option | Description | Selected |
|--------|-------------|----------|
| Yes, a short v1.1 close | Milestone sentence plus one paragraph of measured totals | ✓ |
| Phase 11 section only | Leave milestone wording to /gsd-complete-milestone | |

---

## Claude's Discretion

- Sidecar path and format (git-ignored, never over a committed spike doc).
- How the IN-16 pin test reads the .NET constants.
- Whether the in-process Tools host also moves to the shared folder.
- The wording of `labelled_not_run` in the markdown header.
- Plan split and wave order.

## Deferred Ideas

- A permanent `just frozen-check` recipe, for the next milestone that freezes evidence.
- Moving the remaining inline repo-root finders onto the shared Repo.cs.
- `/gsd-audit-milestone` and `/gsd-complete-milestone` for v1.1, after Phase 11 ships.
