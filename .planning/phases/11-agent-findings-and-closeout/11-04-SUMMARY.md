---
phase: 11-agent-findings-and-closeout
plan: 04
subsystem: tooling
tags: [llm-spike, probes, sigint, sidecar, xunit]

requires:
  - phase: 03.1
    provides: the finding IN-03 (a Ctrl-C after a paid call loses the record of what was spent)
provides:
  - ProbeInterruption, the one interruption and crash wrapper of the four live probes
  - a git-ignored sidecar convention, evals/runs/probes/<probe>-<yyyyMMddTHHmmssZ>.md
affects: [11-closeout (DEBT-15 ledger row IN-03)]

actuals:
  tokens: 12000
  tasks: 2
  commits: 3
plan_head_before: 2634f71504247349237ea786a96f37ce91e4edce
plan_head_after: 5c0fcaf0b616b77837b62746b35a6b3eeaed831f

tech-stack:
  added: []
  patterns:
    - "A paid probe section runs inside ProbeInterruption.RunAsync(probe, outPath, sidecarDirectory, body, partialRecord, spend, onAbort); the body keeps the probe's own atomic --out write and PROBE DONE line"
    - "A sidecar records exception type names only, never an exception message"

key-files:
  created:
    - dotnet/tools/LlmSpike/ProbeInterruption.cs
    - dotnet/tests/Carimbo.Llm.Tests/ProbeInterruptionTests.cs
  modified:
    - dotnet/tests/Carimbo.Llm.Tests/Carimbo.Llm.Tests.csproj
    - dotnet/tools/LlmSpike/AgentProbe.cs
    - dotnet/tools/LlmSpike/SchemaProbe.cs
    - dotnet/tools/LlmSpike/ModelProbe.cs
    - dotnet/tools/LlmSpike/Program.cs

key-decisions:
  - "WriteSidecar throws InvalidOperationException for a path equal to --out before writing anything, and writes through a .tmp file and a non-overwriting File.Move with -2, -3 suffixes, so an abort can never replace a committed spike doc"
  - "Each probe supplies its own PartialRecord from what it already holds sanitised in memory (Doc.Render over the records so far for the agent probe; the doc header, calls and result lines for the schema probe; a calls table for the model probe; the doc text and calls for the gateway spike, never fixtureBodies)"
  - "The sidecar directory is resolved by walking up to the folder holding dotnet/Carimbo.slnx, before the first paid call; when it is not found the probe prints the reason and returns 2"

requirements-completed: [DEBT-15]

duration: 5min
completed: 2026-12-16
status: complete
---

# Phase 11 Plan 04: a cancelled or crashed live probe keeps its paid evidence Summary

**`ProbeInterruption.RunAsync` wraps the paid section of all four live probes: on Ctrl-C (exit 130) or a crash (exit 70) the calls and spend so far go to a git-ignored `evals/runs/probes/` sidecar, and the committed `docs/spikes/` are never touched.**

## Performance

- **Duration:** about 5 min of wall clock
- **Tasks:** 2 of 2 (tracer plus one auto task)
- **Files:** 2 created, 5 modified

## Accomplishments

- IN-03: `ProbeInterruption` (BCL-only, global namespace, linked into `Carimbo.Llm.Tests` as `ProbeBudget.cs` is) with `InterruptedExitCode` 130, `CrashedExitCode` 70, `DefaultSidecarDirectory()`, `RunAsync(...)` and `WriteSidecar(...)`.
- All four probes run their paid section through it, with the probe names `agent`, `schema`, `model` and `gateway`. The agent probe gained `Driver.Current` for the in-flight run's record; the schema probe, model probe and gateway spike gained `PartialRecord()` on `ProbeRun`, `Run` and `LiveRun`. The gateway spike's `onAbort` is `run.CleanTemporaryFiles`. The old "nothing was written" messages are removed. Prompts, budgets, `--out` paths and dry-run paths are unchanged.
- Tests: 14 offline tests in `ProbeInterruptionTests` with a scripted `ILlmGateway` (first call answers and is priced through `ProbeBudget.Answered`, the next throws), no network and no paid call.

## Sidecar format as written

File name `<probe>-<UTC yyyyMMddTHHmmssZ>.md` (a `-2`, `-3` suffix if taken); UTF-8 without BOM, LF; written through `<name>.tmp` and `File.Move` without overwrite.

```
# <probe> probe: interrupted            (or: crashed (<ExceptionType>))

- Spend so far: US$<F8>
- Assumed (calls that may have been billed without a known cost): US$<F8>     (model probe only)

Shapes, counts, status codes and parse outcomes only: no key, prompt, tool result or model text.

<the probe's partial record>
```

The console prints `INTERRUPTED: spend so far US$<F4>[ plus assumed US$<F4>]; partial record at <path>` or `CRASHED (<ExceptionType>): ...`. If the partial-record callback throws the sidecar carries `partial record unavailable (<ExceptionType>)`; if the sidecar write itself fails the line reads `partial record not written (<ExceptionType>)` and the exit code is kept.

## Test names (`Carimbo.Llm.Tests.ProbeInterruptionTests`)

- `A_cancellation_after_a_paid_call_writes_a_sidecar_and_returns_130` (existing `--out` byte-identical)
- `A_cancellation_does_not_create_an_out_file_that_was_absent`
- `A_crash_returns_70_and_records_the_type_name_but_not_the_message` (marker `SECRET-MESSAGE-TEXT` absent)
- `The_console_line_of_a_crash_does_not_carry_the_message_either`
- `An_assumed_amount_is_written_next_to_the_spend`
- `A_body_that_returns_its_exit_code_writes_no_sidecar`, `A_nonzero_exit_of_the_body_is_passed_through_without_a_sidecar`
- `A_sidecar_path_equal_to_out_is_refused_and_the_file_is_untouched`
- `A_name_already_taken_gets_a_numeric_suffix_and_the_first_file_is_kept`
- `A_sidecar_is_utf8_without_bom_and_uses_lf`
- `A_partial_record_callback_that_throws_still_yields_a_sidecar_with_the_spend`
- `The_abort_hook_runs_and_a_throwing_hook_does_not_lose_the_sidecar`
- `A_sidecar_directory_that_cannot_be_created_keeps_the_exit_code`
- `The_sidecar_directory_is_inside_the_git_ignored_evals_runs_folder`

## Dry-run output line

`dotnet run --project dotnet/tools/LlmSpike -- --agent-probe --dry-run --budget-usd 0.10 --cases data/decision --out <scratch>/agent-probe.md` printed `DRY RUN OK: 6 recorded requests checked; wrote <scratch>/agent-probe.md`, and `git diff --quiet v1.0 -- docs/spikes` exited 0. The schema-probe and model-probe dry runs (scratch `--out`) still exit 0.

## Task Commits

1. Task 1 RED: `cd57b52` (`test(11-04)`: tests and csproj link; the build failed because `ProbeInterruption.cs` did not exist)
2. Task 1 GREEN: `e6cd8b2` (`feat(11-04)`: helper and the agent probe wired through it)
3. Task 2: `5c0fcaf` (`feat(11-04)`: schema probe, model probe and gateway spike wired through it)

## Verification

- `just dotnet-check`: exit 0, 2593 tests passed, 0 failed (ProbeInterruptionTests and ProbeBudgetTests included).
- Acceptance criteria: `ProbeInterruption.cs` linked once; `ProbeInterruption.RunAsync` present in all four probe files; no `.Message` read in the helper; no `nothing was written` left in the four probe files; no `fixtureBodies` inside any `PartialRecord` body in `Program.cs`; `git check-ignore -q evals/runs/probes/agent-20260101T000000Z.md` exits 0; `git diff --quiet v1.0 -- docs/spikes` exits 0.
- No live probe, no paid call and no key was used.

## Deviations from Plan

None - plan executed exactly as written. (The plan's TDD RED commit is a compile failure: the test project links a source file that did not exist yet, which is how the red state of a linked helper shows.)

## Known Stubs

None.

## Threat Flags

None. The plan's threats T-11-08, T-11-09 and T-11-10 are mitigated as the register states; no new network or trust-boundary surface was added.

## Self-Check: PASSED

- FOUND: dotnet/tools/LlmSpike/ProbeInterruption.cs
- FOUND: dotnet/tests/Carimbo.Llm.Tests/ProbeInterruptionTests.cs
- FOUND commits: cd57b52, e6cd8b2, 5c0fcaf
