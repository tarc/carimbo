---
created: 2026-12-03T23:31:49.000Z
title: Phase 3.1 open review info findings IN-01 to IN-18
area: general
resolves_phase: 11
severity: cosmetic
source: .planning/phases/03.1-thin-agent-slice/03.1-REVIEW-DISPOSITION.md
findings:
  - IN-01
  - IN-02
  - IN-03
  - IN-04
  - IN-05
  - IN-06
  - IN-07
  - IN-08
  - IN-09
  - IN-10
  - IN-11
  - IN-12
  - IN-13
  - IN-14
  - IN-15
  - IN-16
  - IN-17
  - IN-18
files:
  - .planning/phases/03.1-thin-agent-slice/03.1-REVIEW-DISPOSITION.md
  - .planning/phases/03.1-thin-agent-slice/03.1-REVIEW.md
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-16
status: completed
---

Phase 3.1 review: 18 info findings still open (cosmetic); details per id below

## Problem

Ledger: `.planning/phases/03.1-thin-agent-slice/03.1-REVIEW-DISPOSITION.md`. Every id below is `disposition: open`, severity info, in that ledger. Line numbers are as reviewed and may have moved since.

- IN-01: Orphan comment in the composition root. File: `dotnet/src/Carimbo.Api/Program.cs:19-20`. Source: `03.1-REVIEW.md:307`.
- IN-02: `Truncate` can split a surrogate pair. File: `dotnet/src/Carimbo.Agent/AgentToolbox.cs:519-520`. Source: `03.1-REVIEW.md:315`.
- IN-03: A cancelled or crashed live probe discards paid evidence. File: `dotnet/tools/LlmSpike/AgentProbe.cs:113-129`, `:471-483`. Source: `03.1-REVIEW.md:331`.
- IN-04: Four copies of the enum wire-name helper. File: `dotnet/src/Carimbo.Agent/AgentContract.cs:66`, `dotnet/src/Carimbo.Agent/AgentTelemetry.cs:279-281`, `dotnet/src/Carimbo.Api/DecisionEndpoint.cs:266-268`, `dotnet/src/Carimbo.Api/DecisionEndpoint.cs:322` (inline `SnakeCaseLower.ConvertName`). Source: `03.1-REVIEW.md:339`.
- IN-05: Production-unused API and a destructive generator default. File: `dotnet/src/Carimbo.Decisions/DecisionCase.cs:289-290`, `dotnet/tools/DecisionCases/Program.cs:201-206`. Source: `03.1-REVIEW.md:347`.
- IN-06: No check that the expected tool set was served before the first paid call. File: `dotnet/src/Carimbo.Agent/AgentToolbox.cs:402-414`, `dotnet/src/Carimbo.Agent/AgentRunner.cs:92-99`. Source: `03.1-REVIEW.md:355`.
- IN-07: `Every_property_has_a_description_except_enum_and_ref_nodes` asserts more than its name says. File: `dotnet/tests/Carimbo.Domain.Tests/DecisionSchemaTests.cs:124-137`. Source: `03.1-REVIEW.md:364`.
- IN-08: Several prompt "required words" are trivially present. File: `dotnet/tests/Carimbo.Decisions.Tests/AgentPromptTests.cs:72-87`. Source: `03.1-REVIEW.md:372`.
- IN-09: The leak walks and a few helpers carry dead or divergent logic. File: `dotnet/tests/Carimbo.Tools.Tests/ToolsHostTests.cs:290-320`, `dotnet/tests/Carimbo.Decisions.Tests/DecisionDatasetTests.cs:152-166, 218-224`. Source: `03.1-REVIEW.md:380`.
- IN-10: Test-support duplication across projects. File: `dotnet/tests/Carimbo.{Agent,Decisions,Tools}.Tests/Repo.cs`, `dotnet/tests/Carimbo.Api.Tests/DecisionEndpointTests.cs:537-698`, `dotnet/tests/Carimbo.Agent.Tests/AgentTestSupport.cs:79-135, 13-53`, `dotnet/tests/Carimbo.Tools.Tests/ToolsTestHost.cs`. Source: `03.1-REVIEW.md:391`.
- IN-11: Some helpers and checks rely on fragile structure. File: `dotnet/tests/Carimbo.Agent.Tests/AgentTerminalStateTests.cs:560-565`, `dotnet/tests/Carimbo.Llm.Tests/AnthropicGatewayTests.cs:850-992`, `dotnet/tests/Carimbo.Api.Tests/DecisionTracingTests.cs:164-178`. Source: `03.1-REVIEW.md:399`.
- IN-12: `Nothing_can_execute_a_decision...` checks less than its name says. File: `dotnet/tests/Carimbo.Agent.Tests/AgentTerminalStateTests.cs:256-272`. Source: `03.1-REVIEW.md:410`.
- IN-13: Stale comment in `decision_contract.py` about a not-yet-existing endpoint. File: `python/src/carimbo_evals/decision_contract.py:9-10`. Source: `03.1-REVIEW.md:419`.
- IN-14: Private `_Strict` imported across modules. File: `python/src/carimbo_evals/decision_contract.py:18`. Source: `03.1-REVIEW.md:427`.
- IN-15: `discover_decision_cases` trusts manifest case ids and does not reject duplicates. File: `python/src/carimbo_evals/runner.py:189-216`. Source: `03.1-REVIEW.md:435`.
- IN-16: Decision per-case client timeout covers only the default step budget. File: `python/src/carimbo_evals/runner.py:271-278` (`DECISION_SPEC.timeout_s`). Source: `03.1-REVIEW.md:443`.
- IN-17: A failed grading step hides the run's own exit code in `_decisions-run`. File: `justfile` (`_decisions-run`, step 6). Source: `03.1-REVIEW.md:451`.
- IN-18: Summary is silent about labelled cases that were never run, and about unknown statuses. File: `python/src/carimbo_evals/decision_grader.py:239-247`, `python/src/carimbo_evals/decision_summary.py:218-222`. Source: `03.1-REVIEW.md:459`.

## Solution

Each finding's suggested fix is in the cited review text. When an id is fixed, mark it `fixed` with its commit in the ledger and remove its bullet here; move this file to `.planning/todos/completed/` once no id is left open.
