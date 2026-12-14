# Phase 10: Pipeline findings - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-14
**Phase:** 10-pipeline-findings
**Areas discussed:** Outage cost rule, Pricing-version marker, Negative totals (P1 IN-05), Smaller info-finding calls

---

## Outage cost rule

| Option | Description | Selected |
|--------|-------------|----------|
| Per-attempt proof + documented error statuses | The handler records how every HTTP attempt ended. A call is free when every attempt never reached the provider or got a 4xx other than 408/499. 529 and 5xx are free only if Anthropic's docs say error responses are not billed, cited in D-71. | ✓ |
| Per-attempt proof only | The same, but 5xx and 529 always stay unknown. | |
| The review's rule | Any failure with no response and no cost_warning is free, except timeouts (and 408/499). | |

**User's choice:** Per-attempt proof + documented error statuses.

| Option | Description | Selected |
|--------|-------------|----------|
| One rule, one bound, explained | Each possibly-paid record is charged max(reserve, largest), unknown calls of completed records included. The breakdown of assumed_usd is reported, and the --resume help explains it. | ✓ |
| Cap at one reserve per case | A case's harness errors charge at most one reserve across resumes. | |
| Explain only | Keep the flat reserve and add only the breakdown and the help text. | |

**User's choice:** One rule, one bound, explained (P1 IN-08).

| Option | Description | Selected |
|--------|-------------|----------|
| Unit tests + one e2e pair | .NET handler tests, Python runner and summary tests, and an e2e pair through the scripted host. | ✓ |
| Unit tests only | No new e2e. | |

**User's choice:** Unit tests + one e2e pair.

---

## Pricing-version marker

| Option | Description | Selected |
|--------|-------------|----------|
| 'mixed:' plus the version list | Stays a string with no contract bump; e.g. mixed:anthropic-2026-10-04,anthropic-2026-11-12. | ✓ |
| Bare 'mixed' | The review's sketch; loses which tables priced the run. | |
| New per-attempt field + contract bump | The most explicit, but bumps both contracts and touches the examples, golden responses and models. | |

**User's choice:** 'mixed:' plus the version list.

| Option | Description | Selected |
|--------|-------------|----------|
| The host's current version | Unchanged from today when nothing was priced. | ✓ |
| A fixed 'unpriced' marker | A new value in summaries; golden failure responses change. | |
| You decide | Planner's call. | |

**User's choice:** The host's current version.

---

## Negative totals (P1 IN-05)

| Option | Description | Selected |
|--------|-------------|----------|
| Validator rule on every money field | A new error rule flags any negative amount. The schema and cache keys are unchanged. Stop and ask if any published answer carries a negative. | ✓ |
| Validator rule on invoice_total only | The review's scope. | |
| Won't-fix with a reason | The schema route moves every cache key, and arithmetic rules already catch a lone sign flip. | |

**User's choice:** Validator rule on every money field. The rule's severity and id were left to the planner.

---

## Smaller info-finding calls

| Option | Description | Selected |
|--------|-------------|----------|
| Refuse with exit 2 | https anywhere; plain http only to loopback; checked before the key is read; no override flag. | ✓ |
| Warn on stderr and continue | The review's softer option. | |
| Refuse, with an --allow-insecure-remote flag | Opt-out for a remote http Api. | |

**User's choice:** Refuse with exit 2 (P1 IN-07).

| Option | Description | Selected |
|--------|-------------|----------|
| Every recipe that takes arguments | Quoted positional parameters, validation before start, and a pytest guard. | ✓ |
| Only the cited lines | skeleton and dev-split only. | |

**User's choice:** Every recipe that takes arguments (P3 IN-03).

| Option | Description | Selected |
|--------|-------------|----------|
| Delete NotConfigured; 408→Timeout, 409→ServerError | Nothing produces NotConfigured; the SDK retries both 408 and 409. | ✓ |
| Delete NotConfigured; new Conflict kind for 409 | A new failure.kind value. | |
| Implement NotConfigured instead of deleting it | A code path for a state that startup already rules out. | |

**User's choice:** Delete NotConfigured; 408→Timeout, 409→ServerError (P1 IN-01, IN-02).

The remaining defaults were accepted: P1 IN-06 (actions pinned to SHAs, `!.env.example`), P1 IN-09 (no input echoed in the FormatException message), the IN-07 path anchoring, and P3 IN-01 (look spans up by tag, no sleep).

---

## Claude's Discretion

- DEBT-10: an invalid OTLP endpoint stops startup, naming the variable without printing its value. This was proposed as the default and accepted.
- DEBT-09: ownership comes from how the gateway was registered (factory vs instance). This was proposed as the default and accepted.
- The shape of the per-attempt evidence, the run.json key names, the rule id and severity, the ScriptedHost failure format, and the plan split.

## Deferred Ideas

- An `--allow-insecure-remote` override for a remote plain-http Api, only if a real need appears.
