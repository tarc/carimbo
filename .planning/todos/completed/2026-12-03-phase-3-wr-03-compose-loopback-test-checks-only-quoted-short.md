---
created: 2026-12-03T23:31:09.000Z
title: Phase 3 WR-03: compose loopback test checks only quoted short-syntax ports
area: testing
resolves_phase: 8
severity: minor
source: .planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md
findings:
  - WR-03
files:
  - python/tests/test_repo_layout.py:520-536
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-03
completed: 2026-12-09
status: completed
---

Phase 3 review WR-03 (warning, open): compose loopback test sees only quoted short-syntax ports

## Problem

Ledger: `.planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md`, id WR-03, severity warning, disposition open.
Ledger title: The compose loopback test checks only quoted short-syntax ports (confirms T-03-06 residual)
Source: `git show 16b0195:.planning/phases/03-replayable-runs/03-REVIEW.md`, heading at line 108; the current `03-REVIEW.md` no longer carries this finding.
Current location: `python/tests/test_repo_layout.py:520-536` (`test_compose_starts_a_pinned_loopback_trace_viewer`; the review cites `:183-188`). Re-read: the regex at line 528 is still `r'"(\d+(?:\.\d+){3}:\d+:\d+|\d+:\d+)"'`, so the finding still holds.

**File:** `python/tests/test_repo_layout.py:183-188`
**Issue:** `re.findall(r'"(\d+(?:\.\d+){3}:\d+:\d+|\d+:\d+)"', compose)` matches only a double-quoted mapping that ends right after the container port. These forms are invisible to it, so the test passes while the file publishes the unauthenticated Jaeger UI and OTLP receivers on all interfaces.
- an unquoted entry: `- 0.0.0.0:16686:16686` or `- 4319:4319`
- a protocol suffix: `"4317:4317/tcp"`
- an interpolated host: `"${BIND:-0.0.0.0}:4317:4317"`
- IPv6: `"[::]:4317:4317"`
- long syntax with `published:` and no `host_ip`
- `network_mode: host`

As long as one quoted loopback mapping exists, `assert mappings` and the two `any(...)` checks pass. The current compose file is correct, so this is a guard that does not guard, not a live exposure.

## Solution

**Fix:** Parse the YAML (PyYAML or `ruamel` as a dev dependency, or `yaml` via uv) and check every `services.*.ports` entry in both syntaxes, plus forbid `network_mode: host`.

```python
for svc in doc["services"].values():
    assert svc.get("network_mode") != "host"
    for p in svc.get("ports", []):
        host_ip = p.split(":")[0] if isinstance(p, str) and p.count(":") >= 2 else (p.get("host_ip") if isinstance(p, dict) else None)
        assert host_ip == "127.0.0.1", p
```

When fixed, set the ledger entry to `fixed` with the commit, and move this file to `.planning/todos/completed/`.
