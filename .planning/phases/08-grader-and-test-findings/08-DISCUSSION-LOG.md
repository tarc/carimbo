# Phase 8: Grader and test findings - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md. This log preserves the alternatives considered.

**Date:** 2026-12-04
**Phase:** 08-grader-and-test-findings
**Areas discussed:** Grader strictness vs evidence, Text-equals-XML: extend or narrow, Phase 2 info dispositions, Compose test parser

**Todos:** the five todos tagged `resolves_phase: 8` were folded as assigned by the roadmap. The other 11 keyword matches belong to Phases 9-11 and were not folded.

**Pre-discussion findings that shaped the options:** the gate baseline pins `grader_version: grader-003`. `replay.score_projection` leaves out `schema_validity`. The strict validator flips 0 of 1,920 published outputs. 0 of 3,094 cached outputs contain a duplicate JSON key. PyYAML 6.0.3 is already in `uv.lock` transitively.

---

## Grader strictness vs evidence

| Option | Description | Selected |
|--------|-------------|----------|
| Regrade + compare | Offline regrade of every published run, diff schema_validity and per-case flags, record in 08-VERIFICATION.md | ✓ |
| Committed guard test | Pytest re-running the validator over every fixture output against published counts | |
| Both | Regrade diff plus permanent guard test | |

**User's choice:** Regrade + compare

| Option | Description | Selected |
|--------|-------------|----------|
| Stop and ask | Halt DEBT-01 on any flip and report | ✓ |
| Close WR-06 won't-fix | Revert automatically, close with the DEBT-17 reason | |
| Ship + record | Keep the stricter grader, record the moved count | |

**User's choice:** Stop and ask

| Option | Description | Selected |
|--------|-------------|----------|
| New D-69 entry | Decision record refining the grader decision | ✓ |
| Ledger only | Note in the WR-06 ledger row and VERIFICATION | |

**User's choice:** New D-69 entry

| Option | Description | Selected |
|--------|-------------|----------|
| Grader tests only | Python tests for trailing newline (key, CNPJ) and 2026-02-30; reword the e2e comment | ✓ |
| Shared parity fixture | One invalid-instance list checked by .NET and Python | |

**User's choice:** Grader tests only

---

## Text-equals-XML: extend or narrow

| Option | Description | Selected |
|--------|-------------|----------|
| Extend fully | Every graded field as printed, per-item on its own row, totals by label, installments | ✓ |
| Extend partially + narrow | Cheap fields plus a superseding D-40 note narrowing the claim | |
| Narrow only | Keep the test, narrow the docstring and D-40 | |

**User's choice:** Extend fully

| Option | Description | Selected |
|--------|-------------|----------|
| Stop and ask | Halt on a real printed-vs-XML gap in the frozen dataset | ✓ |
| Documented exclusion | Automatic per-case exclusion list plus a D-40 note | |

**User's choice:** Stop and ask

| Option | Description | Selected |
|--------|-------------|----------|
| All three guards | Negative tests for labels, text-equals-XML and compose | ✓ |
| Only where required | Negative test for DEBT-02 only | |

**User's choice:** All three guards

---

## Phase 2 info dispositions

| Option | Description | Selected |
|--------|-------------|----------|
| Fix all eight | Apply each review's fix; won't-fix only if frozen evidence or the prompt pin is touched | ✓ |
| Fix the guards, close the rest | Fix IN-02/04/07/08, close IN-01/03/05/06 | |
| Decide one by one | Walk each finding | |

**User's choice:** Fix all eight

| Option | Description | Selected |
|--------|-------------|----------|
| Python reads the prompt | Parse `field (LABEL)` pairs from PromptCatalog.cs, assert equal to the Python table | ✓ |
| One shared table file | A committed table both suites load | |
| Comment both tables | Accept the duplication (won't-fix) | |

**User's choice (IN-01):** Python reads the prompt

| Option | Description | Selected |
|--------|-------------|----------|
| Add test + record asymmetry | RepairFeedback test, keep the entry, note the asymmetry refining D-25 | ✓ |
| Drop the entry | Remove the unreachable NULL_VALUE entry | |

**User's choice (IN-06):** Add test + record asymmetry

**Remaining (IN-02/03/04/05/07/08):** the user accepted the review fixes as proposed (version-keyed pin pairs, tpAmb 1 render to a temp dir, case-id regex plus non-blank model, fail fast on aliased or flags enums, AllowDuplicateProperties=false, exact leaf count plus spelling loop).

---

## Compose test parser

| Option | Description | Selected |
|--------|-------------|----------|
| PyYAML direct dev dep | Pin pyyaml==6.0.3 directly, safe_load, check both syntaxes | ✓ |
| `docker compose config` | Normalise via the Docker CLI (needs Docker in CI) | |
| No new dependency | Transitive import or hand parser | |

**User's choice:** PyYAML direct dev dep

---

## Claude's Discretion

- Only the literal `127.0.0.1` passes the compose check (presented at the close; the user went on to write context without objecting).
- DEBT-02 walks the CÁLCULO DO IMPOSTO block in printed order with label followed by value (presented at the close).
- Plan split, whether the D-25 refinement shares D-69 or becomes D-70, per-row matching details, and how the IN-01 test extracts the prompt text.

## Deferred Ideas

None.
