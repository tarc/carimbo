---
phase: 08-grader-and-test-findings
plan: 04
subsystem: testing
tags: [compose, loopback, pyyaml, jaeger, pytest, negative-tests]
status: complete

requires:
  - phase: 08
    provides: plans 08-01 to 08-03 finished first (ordering only; nothing they produce is used)
provides:
  - "compose_exposure_problems(compose): a pure check that a published port passes only with the literal host IP 127.0.0.1, in short or long syntax, and that rejects network_mode host (DEBT-04)"
  - "pyyaml==6.0.3 as a pinned direct dev dependency, after a blocking human check; uv.lock gains exactly two lines"
  - "27 compose tests: the committed file, 14 off-loopback forms, 2 host network modes, 7 accepted forms, 2 empty documents, the two-bad-ports case"
affects: [08-08 ledgers (03 WR-03 cites 33f9b0d and 9105af6)]

actuals:
  tokens: 9000
  tasks: 3
  commits: 3

plan_head_before: d89970ae395c3a8629da58461ae7c9df3c207d4f
plan_head_after: 9105af6c9bc7ced6e61c3f97034674bed93ef2f7

tech-stack:
  added: [pyyaml==6.0.3 (direct dev dependency; already locked transitively through datamodel-code-generator)]
  patterns:
    - "a guard test parses the committed file with yaml.safe_load and hands it to a pure function; negative tests feed the same function YAML text so quoting is exercised as written"

key-files:
  created: []
  modified:
    - python/tests/test_repo_layout.py
    - python/pyproject.toml
    - python/uv.lock

key-decisions:
  - "Only the exact literal 127.0.0.1 passes (fullmatch regex on short syntax, host_ip equality on long syntax); localhost, 127.0.0.2 and [::1] fail"
  - "A port that YAML read as a non-string (unquoted 53:53 is the integer 3233) is a problem naming its type"
  - "The unquoted IPv6 form is not a negative case: it is a YAML parse error before the check runs (RESEARCH Pitfall 5)"
  - "The pin stays 6.0.3, not the newest upload 6.0.4"

requirements-completed: [DEBT-04]

# Metrics
duration: 25min
completed: 2026-12-09
---

# Phase 8 Plan 04: the compose loopback test sees every published port form Summary

**The compose guard now parses compose.yaml with yaml.safe_load and fails on any port published off the literal 127.0.0.1 in any syntax, and on network_mode host, proven by 27 compose tests; pyyaml 6.0.3 is a pinned direct dev dependency after a human check.**

## Performance

- **Duration:** about 25 min (this continuation plus the earlier tracer task)
- **Tasks:** 3 of 3 (Task 2 was the blocking human gate)
- **Files modified:** 3

## Package check

Gate: Task 2, `checkpoint:human-verify`, `gate="blocking-human"`, never auto-approved.

- **Package:** PyYAML 6.0.3 (pin stays 6.0.3, not the newest upload 6.0.4)
- **Human reply:** "approved"
- **Recorded (UTC):** 2026-12-09T23:03:34Z
- **Recorded before:** any change to python/pyproject.toml or python/uv.lock (D-11); committed as eea0431
- **Evidence shown to the human** (orchestrator checked PyPI's JSON API against python/uv.lock): homepage pyyaml.org, source github.com/yaml/pyyaml, sdist uploaded 2025-09-25T21:33:16Z, sdist sha256 `d76623373421df22fb4cf8817020cbb7ef15c725b9d5e45f17e189bfc384190f`, identical in python/uv.lock.

## Commits

| Task | Commit | What |
| ---- | ------ | ---- |
| 1 (tracer) | 33f9b0d | `compose_exposure_problems`, `_published_ports`, the rewritten pinned-loopback test through `yaml.safe_load` |
| 2 (gate) | eea0431 | the package check recorded before any dependency change |
| 3 | 9105af6 | `pyyaml==6.0.3` pin, two-line lock change, the negative and positive tests |

## Accomplishments

- A published port passes only when its host IP is the literal `127.0.0.1`; every bad entry of every service is reported, one problem each, naming the service.
- Every D-12 form fails: unquoted and quoted `0.0.0.0`, bare `4317:4317`, container-only `4317`, `/tcp` and `/udp` suffixes off loopback, an interpolated host, quoted `[::]` and `[::1]`, `localhost`, `127.0.0.2`, the unquoted integer `53:53`, long syntax with no `host_ip` or `0.0.0.0`, and `network_mode: host` in either case.
- Loopback forms pass: short, `/tcp`, `/udp`, a range, `127.0.0.1::4317`, long syntax with `host_ip: 127.0.0.1`, and a service with no `ports`.
- An empty document and an empty `services` mapping are each one problem.
- The committed compose.yaml passes unchanged (byte-identical to v1.0); the image-pin, `:latest` and README assertions stayed.
- `git diff --numstat v1.0 -- python/uv.lock` is `2 0`: exactly the `{ name = "pyyaml" }` line in the project dev list and `{ name = "pyyaml", specifier = "==6.0.3" }` in requires-dev.

## Verification

- `devenv shell -- uv run --project python pytest python/tests/test_repo_layout.py -q -k compose`: 27 passed.
- `devenv shell -- just py-check`: exit 0, 3809 passed, 40 deselected (the one warning is the existing dataset size-budget warning).
- `grep -c "yaml.load(" python/tests/test_repo_layout.py` prints 0.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Ruff E501 on one new test line**
- **Found during:** Task 3, first `just py-check`
- **Issue:** a 102-character line in `test_compose_exposure_fails_on_host_network_mode`
- **Fix:** split the call into a `compose` variable and the problems call
- **Files modified:** python/tests/test_repo_layout.py
- **Commit:** 9105af6

Otherwise, none: the plan executed as written.

## Known Stubs

None.

## Threat Flags

None. T-08-08, T-08-09 and T-08-SC are mitigated as the plan's register states (parsed-port check, `yaml.safe_load` only, blocking human gate plus exact pin plus two-line lock diff).

## Issues Encountered

None.

## Self-Check: PASSED

- python/tests/test_repo_layout.py, python/pyproject.toml, python/uv.lock modified and committed
- Commits 33f9b0d, eea0431 and 9105af6 are ancestors of HEAD
