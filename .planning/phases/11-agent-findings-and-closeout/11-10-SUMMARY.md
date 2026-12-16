---
phase: 11-agent-findings-and-closeout
plan: 10
subsystem: decision-cases
tags: [dotnet, decision-cases, generator, tdd]
requires:
  - phase: 11-agent-findings-and-closeout
    provides: shared test folder (11-01) and Wire.EnumName in tools/DecisionCases/Program.cs (11-03)
provides:
  - DecisionCases.DecisionDirectory (BCL-only, linked into Carimbo.Decisions.Tests) with the narrowed write-mode deletion
  - a generator that keeps and lists files it did not make
  - CaseStore.Exists removed
affects: [decision-cases generator, Carimbo.Decisions]
status: complete
plan_head_before: d13a51fdb4f339188e611d2805ca84a940462b4e
plan_head_after: 55712a5c2833810fe1bb7c987b0ebed08452d18d
actuals:
  tokens: 4500
  tasks: 2
  commits: 3
tech-stack:
  added: []
  patterns:
    - "process-free helper linked into the test project (as ProbeBudget.cs into Carimbo.Llm.Tests)"
key-files:
  created:
    - dotnet/tools/DecisionCases/DecisionDirectory.cs
    - dotnet/tests/Carimbo.Decisions.Tests/DecisionDirectoryTests.cs
  modified:
    - dotnet/tools/DecisionCases/Program.cs
    - dotnet/tests/Carimbo.Decisions.Tests/Carimbo.Decisions.Tests.csproj
    - dotnet/src/Carimbo.Decisions/DecisionCase.cs
    - dotnet/tests/Carimbo.Decisions.Tests/DecisionCaseTests.cs
key-decisions:
  - "Write mode owns only cases/*.json directly under cases/ and the three top-level files manifest.json, policy.json, expected.json; every other unproduced file is logged as `kept (not generated): data/decision/<path>` and left in place (D-06, IN-05)"
  - "--check keeps its own stale comparison and still reports every extra file as stale"
requirements-completed:
  - DEBT-15
duration: about 20 min
completed: 2026-12-16
---

# Phase 11 Plan 10: the decision-case generator keeps files it did not make, and an unused store API goes Summary

The `DecisionCases` generator's write mode now deletes only the files it owns (stale `cases/*.json` directly under `cases/`, and the three known top-level files) and lists every other file as `kept (not generated)`; `CaseStore.Exists`, which had no production caller, is deleted with its four test lines.

## Accomplishments

- `DecisionDirectory.Write(directory, outputs, log, displayPrefix)` moved the write-mode block out of `Program.cs` into a BCL-only, testable helper. It writes each output (`wrote ...`), removes owned stale files (`removed ...`), and returns the kept paths in ordinal order, logging `kept (not generated): data/decision/<path>` for each. A JSON file in a subfolder of `cases/` is kept.
- `Program.cs` write mode calls `DecisionDirectory.Write`; check mode uses `DecisionDirectory.ExistingFiles` and is otherwise unchanged. The local `ExistingFiles` is gone and the old "every unproduced file is removed" comment is replaced by the narrowed rule.
- `DecisionDirectoryTests` (5 tests over a temporary directory, never `data/decision`): stray `README.md` and `cases/notes.txt` survive byte-identical, a stale `cases/dc-999.json` is removed, the kept list and log lines are exact, each of the three known top-level files is removed when stale, and `cases/old/x.json` is kept.
- `CaseStore.Exists` and its doc comment removed; the surrounding tests keep their other assertions (`InvalidCaseIdException` and `CaseNotFoundException` from `Load` still asserted).

## TDD

- RED (`d69ca39`): the test file and a scaffold `DecisionDirectory` that kept the old delete-everything behaviour, linked into the test project. Two tests failed on `Assert.True(Exists("README.md"))` and `Assert.True(Exists("cases/old/x.json"))` (Expected True, Actual False); the other three passed. Semantic assessment: the target tests ran and failed on the planned assertion for the intended reason (the stray file was deleted), not on a build, load or fixture fault. A first attempt failed with `FileNotFoundException` on the read after the delete; the test was tightened to assert existence first so the failure is an assertion. The xUnit v3 console report is not one of the formats `gsd_run check tdd-red-evidence` parses, so no classifier record was produced; the assessment above is the evidence.
- GREEN (`e73c183`): narrowed `Write`, wired `Program.cs`. All 5 tests pass. One fix inside GREEN: the test's expected log order assumed the removed line precedes `README.md`; ordinal order puts `README.md` first, so the test expectation was corrected (test bug, not an implementation change).
- REFACTOR: none needed.

## Verification

- `dotnet test --project tests/Carimbo.Decisions.Tests -- --filter-class Carimbo.Decisions.Tests.DecisionDirectoryTests`: total 5, failed 0, succeeded 5.
- `just dotnet-check`: exit 0, total 2598, failed 0 (build with warnings as errors, format check, all tests including the Api's unknown-case 404).
- `just decision-cases-check`: `decision cases are up to date` (no `stale:` line), after Task 1 and after Task 2.
- `git diff --quiet -- data/decision`: exit 0. The generator was never run in write mode against the repository.
- Acceptance criteria: `DecisionDirectory.Write` in Program.cs = 1; `kept (not generated)` in DecisionDirectory.cs = 1; `DecisionDirectory.cs` link in the csproj = 1; `public bool Exists` outside comments = 0; `store.Exists` in tests = 0; `CaseNotFoundException` in DecisionCaseTests.cs = 1 (>= 1).

## Deviations from Plan

None - plan executed exactly as written. (The RED commit carries a scaffold `DecisionDirectory.cs` with the old behaviour so the test fails on an assertion instead of a build error; GREEN rewrites it.)

## Auth Gates

None.

## Known Stubs

None.

## Threat Flags

None. T-11-19 (a person's file deleted by write mode) and T-11-20 (generated bytes changed or `--check` loosened) are mitigated as planned: the stray-file tests cover the first, and `just decision-cases-check` plus an empty `git diff -- data/decision` cover the second.

## Commits

- `d69ca39` test(11-10): add failing tests for the narrowed decision-case write mode
- `e73c183` feat(11-10): the decision-case generator keeps files it did not make
- `55712a5` refactor(11-10): remove the unused CaseStore.Exists and its test lines

## Self-Check: PASSED

- Created files exist: `dotnet/tools/DecisionCases/DecisionDirectory.cs`, `dotnet/tests/Carimbo.Decisions.Tests/DecisionDirectoryTests.cs`.
- Commits `d69ca39`, `e73c183`, `55712a5` are ancestors of HEAD; `git rev-list --count` from `plan_head_before` is 3.
