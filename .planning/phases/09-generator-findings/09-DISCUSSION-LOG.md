# Phase 9: Generator findings - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-13
**Phase:** 09-generator-findings
**Areas discussed:** Scan-stack import (WR-03), Recipient-name guard, IN-01..IN-08 triage, Where the notes live

---

## Scan-stack import (WR-03)

| Option | Description | Selected |
|--------|-------------|----------|
| Lazy import + test | Move DATASET_SEED out of quota, import dataset modules only inside dataset-build/check, subprocess test for pypdfium2/zxingcpp/reportlab; docstring names those three; ROADMAP criterion reworded | ✓ |
| Docstring only | Delete the lazy-import claim; no code change, no test | |

**User's choice:** Lazy import + test

| Option | Description | Selected |
|--------|-------------|----------|
| Amend ROADMAP now | Reword criterion 3 to pypdfium2, zxing-cpp, reportlab, with the fpdf2 note; DEBT-07 unchanged | ✓ |
| Leave it; explain in VERIFICATION | Keep the text and explain the impossibility at verification | |

**User's choice:** Amend ROADMAP now
**Notes:** Scouting showed that fpdf2 (needed by the skeleton DANFE) imports numpy and Pillow, so the original criterion 3 could not hold.

| Option | Description | Selected |
|--------|-------------|----------|
| Run `check` in a subprocess | Run the command in a fresh interpreter, then check sys.modules | ✓ |
| Import-only subprocess | Only `import carimbo_datagen.cli` | |
| Both build and check | Also run build into a tmp dir | |

**User's choice:** Run `check` in a subprocess

---

## Recipient-name guard

| Option | Description | Selected |
|--------|-------------|----------|
| Raise ValueError | Fail loudly with the case id; no RNG draws, so bytes cannot move | ✓ |
| Draw a new name | Loop until clean; would silently shift later values under another seed | |
| Test only | No guard in the generator | |

**User's choice:** Raise ValueError

| Option | Description | Selected |
|--------|-------------|----------|
| Committed data + guard test | Scan all committed dest/xNome, a negative guard test, and the `test_danfe_labels.py` assertion | ✓ |
| Committed data only | No negative guard test | |

**User's choice:** Committed data + guard test

| Option | Description | Selected |
|--------|-------------|----------|
| Limit + why + production gap | Truncation risk, generator refuses such names, real DANFEs can have them, an address-anchored rule needs a new prompt version | ✓ |
| Limit only | One sentence | |

**User's choice:** Limit + why + production gap

---

## IN-01..IN-08 triage

| Option | Description | Selected |
|--------|-------------|----------|
| Fix all; IN-04 code won't-fix | Phase 8 D-10 rule; IN-04's documentation half done; IN-06 and IN-07 fixed by notes | ✓ |
| Fix code findings only | IN-04, 06 and 07 won't-fix, with no doc changes | |

**User's choice:** Fix all; IN-04 code won't-fix

| Option | Description | Selected |
|--------|-------------|----------|
| Pointer + cite measured slices | D-41 pointer in scan.py; note that published runs now measure mild vs severe, n=5 | ✓ |
| Pointer + human cross-check | Also transcribe nfe-0143 at a human checkpoint | |
| Pointer only | Comment only | |

**User's choice:** Pointer + cite measured slices

| Option | Description | Selected |
|--------|-------------|----------|
| All four bullets | Shared module for the helpers and package list, one `_ST_CODES`, `_length_tag` from the bands | ✓ |
| Helpers only | Leave the duplicated constants | |

**User's choice:** All four bullets

| Option | Description | Selected |
|--------|-------------|----------|
| Scope both to the write | Save and restore useA85 next to the SOURCE_DATE_EPOCH pin; tolerant pop; single-thread docstring; restore tests | ✓ |
| Set useA85 once at import | A global change at import remains | |
| Add a threading.Lock too | Speculative | |

**User's choice:** Scope both to the write

---

## Where the notes live

| Option | Description | Selected |
|--------|-------------|----------|
| New D-70 refining D-40/D-41 | One record for IN-04, IN-06 and IN-07; docs-check range moves to D-70 | ✓ |
| Split by topic | ICMS-on-gross in DANFE-MAPPING.md, the rest in D-70 | |
| Code comments + ledger only | No new decision record | |

**User's choice:** New D-70 refining D-40/D-41

| Option | Description | Selected |
|--------|-------------|----------|
| Yes, one record for the phase | D-70 also records WR-04, DEBT-05 and WR-03 behaviour with commits and the byte-identity statement | ✓ |
| Notes only | Behaviour changes recorded only in the ledger, tests and the mapping doc | |

**User's choice:** Yes, one record for the phase

---

## Claude's Discretion

- WR-04: the tag function's shape and how its test is built (not discussed; offered and accepted at the close).
- Which light module receives DATASET_SEED, and the name of the shared module.
- The ledger disposition token for IN-04's won't-fix.
- Plan split and ordering.

## Deferred Ideas

- An address-anchored recipient-name rule (needs a new prompt version).
- A human cross-check of nfe-0143 at blur severe.
- A discount cap below the gross total (would change dataset-001).
