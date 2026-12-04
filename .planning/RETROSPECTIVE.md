# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v1.0 — Extraction, measured

**Shipped:** 2026-12-03
**Phases:** 8 (1, 2, 3, 3.1, 4, 5, 6, 7) | **Plans:** 114 | **Sessions:** not tracked

### What Was Built
- A C# → JSON Schema → Pydantic contract chain with stale-artifact gates, and a .NET extraction pipeline with 30 deterministic validator rules and a bounded, recorded repair loop.
- A request-hash response cache that makes every model answer replayable, with one retry owner, per-call cost accounting and costed spans in Jaeger.
- A thin agent slice: a read-only stateless MCP Tools host, a hand-written tool-use loop with code-owned escalation, and later a recipient guard.
- A seeded, byte-reproducible 154-case synthetic dataset with image-only degraded twins.
- Whole-invoice grading, Wilson intervals on distinct invoices, failure tags and a refusing `compare`.
- A keyless PR gate over a 20-case CI subset, a capped live tier, and a published Haiku 5.5 / Sonnet 5.5 results table.

### What Worked
- Walking skeleton first: Phase 1 ran the whole measurement loop end to end on production code before any breadth, so every later phase widened one part of a loop that already worked.
- Replay as the reproducibility mechanism: because current models take no temperature, committed cache fixtures made published runs, the PR gate and the read_only recipes deterministic and free.
- Declaring before measuring: the primary metric (D-42), the frozen failure tags (D-48), the US$12 Phase 6 cap (D-50) and the one extra test look (D-52) were all recorded before the data they govern was seen.
- Every generated artifact has a `--check` twin in `just check`, so drift between C#, schema, Python models, datasets and goldens fails CI instead of surfacing in a run.

### What Was Inefficient
- Ten gap-closure plans across Phases 1 to 4 (3, 3, 1 and 3): verification found gaps the original plans missed, often typed-failure edge cases such as nulls, wrong-case enums and oversized amounts.
- Review findings accumulated: 57 review findings of Phases 1 to 4 and 3.1 stayed open until the close, when a quick task captured them as 16 todos.
- Paid runs stopped early for budget or infrastructure reasons: the Phase 5 dev run hit its US$2.50 cap at 51 of 54 cases, and the first Sonnet test run stopped on `cost_cap` for a reason that was not spend (D-61).
- Phase 6 grew to 21 plans, the largest phase, as replay mode, publishing, the gate, the live tier and results all landed together.
- The milestone closed without an audit, and with every phase's verification stale to the GSD tool, because quick-task fixes after the last verification were never re-verified.

### Patterns Established
- Decision records as superseding entries (D-01 to D-68), checked by `just docs-check`, and referenced by id from code, plans and the README.
- Live paid steps only through named `just` recipes with a per-run cap, a reserve and an approval checkpoint per step.
- Published runs carry their fixtures (`evals/reports/` + `evals/fixtures/`), and every figure in the docs is anchored to a committed summary (`results --check`).
- Null results are published as null (Phase 7), and a misread case is published rather than tuned away (dc-004).

### Key Lessons
1. Size live caps from a dry-run cost estimate with headroom; a cap that stops a run at 51 of 54 cases costs a re-run and a caveat on every figure.
2. Settle review findings inside the phase that produced them, or record each as a todo when the phase ships, rather than letting them pile up until the milestone close.
3. Re-verify a phase (or at least note it) after any post-verification fix that touches covered files, so the close can be a verified closeout.
4. Run `/gsd-audit-milestone` before `/gsd-complete-milestone`.
5. When a planning tool's default (here, archiving phase directories) would break repo gates that link into `.planning/`, check the links and tests before running it.

### Cost Observations
- Model mix: not tracked
- Sessions: not tracked
- Notable: recorded live spend per phase included US$0.26 for the Phase 1 spike, US$2.31 for the Phase 5 dev run, about US$8.2 for Phase 6 under its US$12 cap, and US$0.69 for Phase 7; every rerun after recording was served from the cache at US$0.

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Sessions | Phases | Key Change |
|-----------|----------|--------|------------|
| v1.0 | not tracked | 8 | Walking skeleton first, then one widened loop part per phase; replay fixtures as the reproducibility mechanism |

### Cumulative Quality

| Milestone | Tests | Coverage | Zero-Dep Additions |
|-----------|-------|----------|-------------------|
| v1.0 | 1088 pytest functions, 778 xUnit facts and theories (counted in source, not runs) | not measured | Carimbo.Domain stays dependency-free |

### Top Lessons (Verified Across Milestones)

1. (Needs a second milestone to cross-validate.)
