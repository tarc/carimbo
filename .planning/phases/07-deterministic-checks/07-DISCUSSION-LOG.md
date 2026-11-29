# Phase 7: Deterministic checks - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-29
**Phase:** 07-deterministic-checks
**Areas discussed:** Barcode key in pipeline, Recipient guard behavior, The test look and budget, Ablation and key_source reporting

Context shown before the questions: on the Haiku 5.5 dev run `access_key` is 54/54 and `issuer.cnpj` 53/54; D-02's 12/30 → 24/30 estimate came from Haiku 4.5. The Sonnet 5.5 test run alone cost US$6.63, over the US$5 per-phase rule.

---

## Barcode key in pipeline

**Where the decoded key enters**

| Option | Description | Selected |
|--------|-------------|----------|
| Override after each attempt | Decode at intake; after each answer, before validators, a check-digit-valid barcode key replaces access_key; prompt and first attempts unchanged, so cache hits | ✓ |
| Hint in the prompt | New prompt version with the key; every request changes, full paid run, drift mixed in | |
| Both | Hint plus override | |

**Issuer CNPJ mismatch against the barcode key**

| Option | Description | Selected |
|--------|-------------|----------|
| Flag into repair loop | issuer.cnpj stays; KEY_ISSUER_CNPJ_MISMATCH feeds the unchanged repair loop | ✓ |
| Overwrite from the key | Copy the key's CNPJ segment into issuer.cnpj | |
| Flag only, no repair | Finding kept, no repair triggered | |

**User's choice:** the recommended options. Remaining barcode details left to Claude.

---

## Recipient guard behavior

**Final decision on recipient ≠ buyer after a model approve**

| Option | Description | Selected |
|--------|-------------|----------|
| Force reject | Reject, cause none (rule 2); model decision kept | ✓ |
| Escalate | Needs a new labelling version and cause | |

**Override escalate too?**

| Option | Description | Selected |
|--------|-------------|----------|
| Only override approve | Literal AGT-07; escalate stands | ✓ |
| Enforce rule 2 fully | Any non-reject becomes reject | |

**How the guard is measured**

| Option | Description | Selected |
|--------|-------------|----------|
| New capped Haiku 5.5 run | 8 cases live, published with fixtures for keyless replay | ✓ |
| Free local replay of the 3.1 run | Haiku 4.5, fixtures not committed | |
| Both | | |

**User's choice:** the recommended options.

---

## The test look and budget

**How the one test look runs**

| Option | Description | Selected |
|--------|-------------|----------|
| Both models, reuse Phase 6 answers | read_write cache seeded from the Phase 6 test fixtures; paired diff is the code change alone | ✓ |
| Both models, fresh runs | About US$7.1, needs a cap exception, includes drift | |
| Haiku 5.5 only, reuse answers | No Sonnet comparison, against D-52's "same models" | |

**If dev shows no gain**

| Option | Description | Selected |
|--------|-------------|----------|
| Take it and publish | Pre-declared, so it runs regardless; a null result is a result | ✓ |
| Skip if dev shows nothing | Saves the look but weakens the pre-declaration | |

**Phase cap**

| Option | Description | Selected |
|--------|-------------|----------|
| US$5 phase cap, per-step caps | Standing rule; per-step caps at approval checkpoints from counted misses | ✓ |
| Lower phase cap | e.g. US$2 one-time | |
| Higher one-time cap | Above US$5, like Phase 6's US$12 | |

**User's choice:** the recommended options.

---

## Ablation and key_source reporting

**key_source reporting**

| Option | Description | Selected |
|--------|-------------|----------|
| Additive summary section | Per-source counts and correct-invoice rate with Wilson CI; own RESULTS table; grades unchanged | ✓ |
| Declared slice | slices_version bump after the holdout was seen | |
| Run-level counts only | No accuracy split | |

**MEAS-01 pipeline and model**

| Option | Description | Selected |
|--------|-------------|----------|
| Phase 7 pipeline, Haiku 5.5 dev | Repair-0 served from cache, about US$0 | ✓ |
| Phase 6 baseline pipeline | From the published dev fixtures | |
| Both | | |

**User's choice:** the recommended options.

---

## Claude's Discretion

- Barcode decode DPI, retries, rotation; trust rule (pattern and check digit); key_source wire names; the field for the model's own reading.
- Recipient comparison details, guard tool calls, `decided_by` name, guard record fields, contract bumps.
- Repair-damage metric definition; fixture seeding of the cache; recipe and report names; gate baseline update; DECISIONS numbering (next D-64).
- Cross-tab of runtime key_source against the dataset's `barcode_unreadable` tag.

Found during context writing: `compare` refuses an older `summary_version`, so the key_source section must not break comparability with the Phase 6 summaries. This is recorded as a hard constraint in CONTEXT D-11.

## Deferred Ideas

None.
