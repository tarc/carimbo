# Milestones

## v1.0 Extraction, measured (Shipped: 2026-12-03)

**Delivered:** Brazilian NF-e DANFE PDFs extracted into strictly typed, validated invoice records through a .NET pipeline, plus a thin read-only MCP agent slice that decides approve / reject / escalate, all measured by a reproducible Python eval suite whose published runs replay with no API key and whose CI subset gates every PR.

**Phases completed:** 8 phases (1, 2, 3, 3.1, 4, 5, 6, 7), 114 plans, 249 tasks

**Key accomplishments:**
- One contract chain from pure C# records to canonical and model-facing JSON Schema and generated Pydantic models, with stale-artifact gates in CI (Phase 1, D-18).
- Full DANFE-visible extraction target, 30 deterministic validator rules and a bounded repair loop that records every attempt and never invites fabricated identifiers (Phase 2, D-22 to D-25).
- Request-hash response cache with replay modes, one retry owner, per-call cost accounting and content-free costed spans in a local Jaeger (Phase 3, D-27 to D-33).
- Thin agent slice: a stateless read-only MCP Tools host, a hand-written tool-use loop with code-owned escalation and eight graded decision cases (Phase 3.1, D-34 to D-39).
- Seeded, byte-reproducible dataset of 154 synthetic cases (90 text-layer bases, 64 image-only degraded twins), gated by the .NET validators (Phase 4, D-40, D-41).
- Whole-invoice grading with optimal row matching, Wilson intervals on distinct invoices, failure tags and a refusing `compare` with an exact McNemar test (Phase 5, D-42 to D-49).
- Fork-safe PR gate replaying a 20-case CI subset against an exact committed baseline, a capped live tier, and a published Haiku 5.5 / Sonnet 5.5 test-split results table in `docs/RESULTS.md` (Phase 6, D-50 to D-63).
- Barcode-first access key at intake and a recipient guard on the agent, measured against the Phase 6 baseline with null results stated as null (Phase 7, D-64 to D-68).

**Stats:**
- Timeline: 2026-10-03 → 2026-12-03 (61 days), 899 commits, 16 merged pull requests
- Code: about 31.7k lines of C# (102 files) and 35.8k lines of Python (80 files, generated models excluded)
- Decision records: D-01 to D-68 in `docs/DECISIONS.md`
- Git range: `f25af66` (initial commit) → `cc73958` (merge of PR #16)

**Closeout:** override_closeout
- No milestone audit (`/gsd-audit-milestone`) was run before the close.
- Known verification overrides: every phase's `*-VERIFICATION.md` reads `status: passed`, but the GSD tool reports all eight as stale because covered files changed after each verification (later phases for Phases 1 to 6; quick task 261203-upp for Phase 7's `summary.py`). The phases were not re-verified.
- Known verification overrides: 16 newly acknowledged, 0 carried forward from a prior close (see STATE.md Deferred Items): the todos holding the open review findings of Phases 1 to 4 and 3.1.
- Phase directories were kept in place (`--no-archive-phases`) because README.md, docs/DECISIONS.md and `test_readme_drift.py` link to `.planning/phases/`.

**Archive:** [`milestones/v1.0-ROADMAP.md`](milestones/v1.0-ROADMAP.md), [`milestones/v1.0-REQUIREMENTS.md`](milestones/v1.0-REQUIREMENTS.md)

---
