---
phase: 11-agent-findings-and-closeout
plan: 01
subsystem: testing
tags: [xunit, shared-test-support, leak-walk, linked-files]

requires:
  - phase: 03.1
    provides: the findings IN-09 (three leak walks) and IN-10 (copied Repo.cs files)
provides:
  - dotnet/tests/Shared/Repo.cs, the one repo-root finder of Tools, Decisions and Agent tests
  - dotnet/tests/Shared/Leaks.cs, the one leak walk with the intent words and the context in its message
affects: [11-09 (adds scripted fixtures and the in-process Tools host to the same folder)]

actuals:
  tokens: 4800
  tasks: 3
  commits: 3
plan_head_before: e18aaf9eda38d42bd655134b6388e1fa05f4520d
plan_head_after: ca896921a28a897918bea6875d2a171df28204ff

tech-stack:
  added: []
  patterns:
    - "Shared test support is linked, not referenced: Compile Include with Link plus a global Using, no project in Carimbo.slnx"

key-files:
  created:
    - dotnet/tests/Shared/Leaks.cs
  modified:
    - dotnet/tests/Shared/Repo.cs
    - dotnet/tests/Carimbo.Tools.Tests/Carimbo.Tools.Tests.csproj
    - dotnet/tests/Carimbo.Tools.Tests/ToolsHostTests.cs
    - dotnet/tests/Carimbo.Decisions.Tests/Carimbo.Decisions.Tests.csproj
    - dotnet/tests/Carimbo.Decisions.Tests/DecisionDatasetTests.cs
    - dotnet/tests/Carimbo.Decisions.Tests/CaseToolCatalogTests.cs
    - dotnet/tests/Carimbo.Agent.Tests/Carimbo.Agent.Tests.csproj
  deleted:
    - dotnet/tests/Carimbo.Tools.Tests/Repo.cs
    - dotnet/tests/Carimbo.Decisions.Tests/Repo.cs
    - dotnet/tests/Carimbo.Agent.Tests/Repo.cs

key-decisions:
  - "Leaks.In flags member names too when they hold a forbidden text, and AssertNone checks the raw payload case-insensitively: the merged walk is at least as strict as each of the three copies (D-03)"
  - "Committed_case_files_carry_no_label calls Leaks.AssertNone on the raw file text, so approve-, escalate- and reject- are checked on every committed case file"

requirements-completed: [DEBT-15]

duration: 12min
completed: 2026-12-16
status: complete
---

# Phase 11 Plan 01: the shared test-support folder, `Repo.cs` and one `Leaks` helper Summary

**The three copied `Repo.cs` files became one linked `dotnet/tests/Shared/Repo.cs`, and the three leak walks became one `Leaks` helper that checks the intent words everywhere and names the tool and case in its failure message.**

## Performance

- **Duration:** about 12 min
- **Tasks:** 3 of 3
- **Files:** 7 modified or created, 3 deleted, 1 moved

## Accomplishments

- `dotnet/tests/Shared/Repo.cs` (namespace `Carimbo.Tests.Shared`) is linked into Carimbo.Tools.Tests, Carimbo.Decisions.Tests and Carimbo.Agent.Tests with `<Compile Include="../Shared/Repo.cs" Link="Shared/Repo.cs" />` and a global `<Using Include="Carimbo.Tests.Shared" />`; the three copies are deleted and `dotnet/Carimbo.slnx` is unchanged.
- `dotnet/tests/Shared/Leaks.cs` holds `ForbiddenMembers`, `ForbiddenText`, `In(JsonNode?, string)` and `AssertNone(string, string)`. Member names are matched case-insensitively against the five forbidden members and against the four forbidden texts; string values and the raw payload are matched against the four texts, case-insensitively. A failure reads like `get_invoice dc-003: label-like content at $.x; text approve-`.
- `ToolsHostTests` calls `Leaks.AssertNone(text, tool + " " + id)` and `Leaks.AssertNone(..., "get_policy")`; its two arrays, its assert helper and its nested walk are gone. The served tool list pin (`PinnedToolListSha256`) and the committed decision cases are unchanged.
- `DecisionDatasetTests.Committed_case_files_carry_no_label` now runs `Leaks.AssertNone` on the raw text of each case file, which adds the intent words (approve-, escalate-, reject-) that its own walk lacked. `CaseToolCatalogTests` uses `Leaks.AssertNone(text, id)` and `Leaks.In`. Both self-tests keep their expected path lists unchanged and pass.

### Re-check of the strict walk on the committed cases (D-03)

`grep -ciE 'approve-|escalate-|reject-|decision-labels'` over `data/decision/cases/*.json`, run in this plan:

| File | Hits |
|------|------|
| dc-001.json | 0 |
| dc-002.json | 0 |
| dc-003.json | 0 |
| dc-004.json | 0 |
| dc-005.json | 0 |
| dc-006.json | 0 |
| dc-007.json | 0 |
| dc-008.json | 0 |

The python check printed `8 case files, hits: []`, and the stricter walk passes in `Committed_case_files_carry_no_label` (Carimbo.Decisions.Tests: 142 passed). `git diff --quiet -- data/decision` exits 0.

## Task Commits

1. Task 1 (tracer): shared folder through Carimbo.Tools.Tests: `768841e` (Tools.Tests 21 passed; the tracer verify passed end to end, so expansion went ahead)
2. Task 2: Decisions.Tests on the shared helpers: `ddefc49`
3. Task 3: Agent.Tests on the shared `Repo.cs`: `ca89692`

## Verification

- `just dotnet-check`: exit 0, `Test run summary: Passed!`, total 2565, failed 0, succeeded 2565, skipped 0. Build with warnings as errors and `dotnet format --verify-no-changes` passed with the linked files.
- Acceptance criteria of all three tasks re-run: all pass (`find dotnet/tests -maxdepth 2 -name Repo.cs ! -path '*/Shared/*'` lists nothing; `grep -c 'Carimbo.Tests' dotnet/Carimbo.slnx` prints 0; no `static readonly string[] Forbidden` left in ToolsHostTests; no `static List<string> LeaksIn` left in the Decisions tests).

## Deviations from Plan

None - plan executed exactly as written. One small shape choice inside the plan's freedom: `No_rendering_carries_a_label_a_rule_name_or_a_filesystem_path` passes only the case id as context (the renderings are anonymous functions with no name), where the plan offered `id + " " + rendering`.

## Issues Encountered

None.

## Known Stubs

None.

## Threat Flags

None. T-11-01 is mitigated: the merged walk is never narrower than the strictest copy (members and texts case-insensitive, names, values and raw text all covered), and both self-tests keep their expected lists. T-11-02 is mitigated by the green `just dotnet-check`.

## Next Phase Readiness

Plan 11-09 can add the scripted fixtures and the in-process Tools host to `dotnet/tests/Shared/` with the same Compile Include and Link pattern.

## Self-Check: PASSED

- FOUND: dotnet/tests/Shared/Repo.cs, dotnet/tests/Shared/Leaks.cs
- Deleted as planned: the three project `Repo.cs` copies
- FOUND commits: 768841e, ddefc49, ca89692 (ancestors of HEAD)
