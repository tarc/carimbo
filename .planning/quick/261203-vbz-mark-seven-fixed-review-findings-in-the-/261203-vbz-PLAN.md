---
phase: quick-261203-vbz
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - .planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md
  - .planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md
  - .planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md
  - .planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md
  - README.md
autonomous: true
requirements:
  - QUICK-261203-vbz
estimate:
  tokens: 25000
  raw_tokens: 25000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "Each of the seven findings (01 WR-07, 01 WR-04, 02 WR-03, 02 WR-06, 03 WR-01, 03 WR-05, 04 WR-01) reads `disposition: fixed` in its ledger's frontmatter entry and `fixed` in its table row, and the row's Source cell names the commit that fixed it"
    - "The five rows the current review file does not report (01 WR-04, 02 WR-03, 02 WR-06, 03 WR-01, 03 WR-05) keep the trailing `(not in the current review)` marker after the new Source; the two rows the review does report (01 WR-07, 04 WR-01) carry no marker"
    - "The `open:` counts read 10 (01, of 17), 12 (02, of 15), 6 (03, of 8) and 11 (04, of 12); 02 WR-04 stays `open`; no title, severity, other row, `total:` or `recorded:` line changes (the four ledgers differ from 94b711f by exactly 18 changed lines)"
    - "After the ledger commit, the reconcile block of the code-review-disposition step reports each of the four ledgers unchanged with those counts and creates no commit"
    - "Every cited commit (f3a5007, 21c4a29, f99158c, 884b43c, 01b2511) is an ancestor of HEAD and changes the file its finding names"
    - "README.md states the Phase 4 review status as WR-01 fixed and 11 open, and states the Phase 2 review warnings as WR-01, WR-02, WR-04 and WR-05 open with WR-03 and WR-06 fixed; `test_readme_drift.py`, `test_results_drift.py` and `carimbo-evals results --check` pass"
  artifacts:
    - path: ".planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md"
      provides: "WR-07 and WR-04 fixed, open 10 of 17"
      contains: "| WR-07 | warning | fixed | phase 05 review fix IN-05 (f3a5007) |"
    - path: ".planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md"
      provides: "WR-03 and WR-06 fixed, WR-04 still open, open 12 of 15"
      contains: "| WR-03 | warning | fixed | plan 03-06 (f99158c) (not in the current review) |"
    - path: ".planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md"
      provides: "WR-01 and WR-05 fixed, open 6 of 8"
      contains: "| WR-05 | warning | fixed | quick 261203-upp (01b2511) (not in the current review) |"
    - path: ".planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md"
      provides: "WR-01 fixed, open 11 of 12"
      contains: "| WR-01 | warning | fixed | quick 261203-upp (21c4a29) |"
    - path: "README.md"
      provides: "Phase 4 and Phase 2 review-status sentences that match the ledgers"
      contains: "WR-01, WR-02, WR-04 and WR-05 stay open"
  key_links:
    - from: ".planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md"
      to: ".planning/phases/01-walking-skeleton/01-REVIEW.md"
      via: "the reconcile keeps an in-review row's recorded disposition only while the frontmatter `title:` equals the review's `### WR-07:` heading, so titles stay untouched"
    - from: ".planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md"
      to: ".planning/phases/04-synthetic-dataset/04-REVIEW.md"
      via: "same title match for the in-review row WR-01 (`### WR-01:` at 04-REVIEW.md line 80)"
    - from: "README.md"
      to: ".planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md"
      via: "Phase 4 bullet of Verification and UAT links the ledger and states its fixed and open counts"
    - from: "README.md"
      to: ".planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md"
      via: "last bullet of Verification and UAT links the ledger and names its open warnings"
---

<objective>
Record in the phase 1 to 4 code-review disposition ledgers that seven findings are fixed in code, so the ledgers stop reporting them as open:

| Ledger | Finding | Fixed by | Source cell to write |
|---|---|---|---|
| 01 | WR-07 (grader traceback on a structurally wrong record) | f3a5007, `fix(05): IN-05 grade reports malformed run files and unsafe case ids cleanly`: `_read_records` in `python/src/carimbo_evals/grader.py` raises `ValueError` for a non-object record or a non-string `case_id` | `phase 05 review fix IN-05 (f3a5007)` |
| 01 | WR-04 (`carimbo-datagen build --case X` overwrites the manifest) | 21c4a29 (quick 261203-upp) | `quick 261203-upp (21c4a29)` + marker |
| 02 | WR-03 (runner 900 s read timeout) | f99158c, `feat(03-06): ...`: the read timeout went from 900 s to 2700 s per D-28 (later moved to the per-spec `timeout_s` by 3bfcdc7) | `plan 03-06 (f99158c)` + marker |
| 02 | WR-06 (`schema-check` misses new or staged artifacts) | 21c4a29 | `quick 261203-upp (21c4a29)` + marker |
| 03 | WR-01 (cache entry with JSON null read as a hit) | 884b43c | `quick 261203-upp (884b43c)` + marker |
| 03 | WR-05 (`summary.md` under-reports spend when incurred cost is unknown) | 01b2511 | `quick 261203-upp (01b2511)` + marker |
| 04 | WR-01 (`dataset-build --out DIR` deletes unlisted files) | 21c4a29 | `quick 261203-upp (21c4a29)` |

"+ marker" means the existing ` (not in the current review)` text stays after the new source. 02 WR-04 is only partly fixed and stays `open`; every other row stays as it is.

The README states two review-status facts that this change makes false (the Phase 4 bullet says all 12 Phase 4 findings are open, and the last Verification and UAT bullet names a range of open Phase 2 warnings that includes WR-03 and WR-06), so Task 2 restates those two sentences.

Purpose: the ledgers and the README are the evidence a reviewer reads for review follow-through. This branch ships the fixes (quick 261203-upp), so the records ship in the same PR.

Output: four edited ledgers and two README sentences. No code, no provider key, no paid step.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@AGENTS.md
@.planning/quick/261203-upp-fix-five-open-review-warnings-and-the-us/261203-upp-SUMMARY.md
@.planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md
@.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md
@.planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md
@.planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md

Branch: `gsd/quick-261203-upp-fix-five-open-review-warnings-and-the-us`, on purpose: the ledger rows ship in the same PR as the fixes they record. Plan base: 94b711f (clean tree). Commit each task as `docs(quick-261203-vbz): ...` (conventional commits, English), ending with the attribution trailer lines the session gives.

Source coverage audit (a quick task has no REQUIREMENTS IDs, RESEARCH or CONTEXT decisions; the goal is the seven findings and the orchestrator's verifications):

| Item | Source | Task |
|---|---|---|
| 01 WR-07 fixed | orchestrator table | Task 1 |
| 01 WR-04 fixed | orchestrator table | Task 1 |
| 02 WR-03 fixed | orchestrator table | Task 1 |
| 02 WR-06 fixed | orchestrator table | Task 1 |
| 03 WR-01 fixed | orchestrator table | Task 1 |
| 03 WR-05 fixed | orchestrator table | Task 1 |
| 04 WR-01 fixed | orchestrator table | Task 1 |
| 02 WR-04 stays open, every other row unchanged | orchestrator | Task 1 gates |
| Reconcile keeps the seven rows, run after the ledger commit, any follow-up commit inspected | orchestrator | Task 1 verify |
| `test_readme_drift.py` passes | orchestrator | Task 2 verify |
| README sentences that this change makes false | planner (consequence of Task 1) | Task 2 |

Capability checkpoints: the security contribution applies (`<threat_model>` below, ASVS level 1, block on high; no threat rates high). ai-integration (API coverage), assumption-delta and schema-gate do not apply: this is a planning-ledger and README text edit that integrates no external API, changes no identity model or required field, and touches no ORM schema file.

Facts established while planning, so the executor does not need to re-derive them:
- No phase 01 to 04 directory holds a `*-REVIEW-FIX.md` or `*-REVIEW-FIX.iter*.md`, so no fix report can override a hand-set disposition during the reconcile.
- How the reconcile reads a ledger: it parses table rows of the shape `| id | severity | disposition | source |`, strips a trailing ` (not in the current review)` from the source, and re-appends it to every row whose id the review file does not report. A recorded non-`open` disposition survives for an in-review row only while the frontmatter `title:` equals the review heading (titles are untouched here), and always survives for a carried row. The `recorded:` line is excluded from its unchanged comparison, so `recorded:` stays as it is.
- Dry run on scratch copies (the reconcile with its commit lines removed): before the edit it reported `unchanged: 12 of 17`, `14 of 15`, `8 of 8`, `12 of 12`; after applying exactly the edits of Task 1 it reported `unchanged: 10 of 17`, `12 of 15`, `6 of 8`, `11 of 12`, and `git diff --shortstat` of the copies was `4 files changed, 18 insertions(+), 18 deletions(-)`.
- The reconcile ends by running the GSD commit helper with the message `docs(NN): record code review disposition` and `--files <ledger>` whenever `commit_docs` is true (it is). With an unchanged ledger the helper finds nothing to commit; with an uncommitted hand edit it would commit that edit under its own message. Hence the order in Task 1: commit the ledgers first, then run the reconcile.
- Commit checks (measured): f3a5007 changes `python/src/carimbo_evals/grader.py`; 21c4a29 changes `python/src/carimbo_datagen/cli.py` (01 WR-04), `justfile` (02 WR-06) and `python/src/carimbo_datagen/dataset.py` (04 WR-01); f99158c changes `python/src/carimbo_evals/runner.py`; 884b43c changes `dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs`; 01b2511 changes `python/src/carimbo_evals/summary.py`. All five are ancestors of HEAD.
- README: the two sentences are lines 352 (Phase 4 bullet) and 357 (last bullet of `### Verification and UAT`). Both are outside the `<!--figures:begin-->`/`<!--results:begin ...-->` regions (the last one ends at line 327), so the results lint does not apply to them. No README sentence states the review status of phases 1 or 3.
- The UF `EX` example in the README's Phase 2 bullet is still true and still unledgered: `Identifiers.UfCodes` (`dotnet/src/Carimbo.Validation/Identity.cs:23-52`) lists the 27 Brazilian UFs and no `EX`, and `CheckUf` (lines 271-276, called for `recipient.uf` at line 177) adds `UF_UNKNOWN` for any other value. The first Phase 2 review (commit 040fd0f) reported it as `### WR-02: Foreign recipients (UF = "EX") are reported as an error`; the 02-13 re-review reused WR-02 for the recipient-name finding, and the ledger replaced the open row.
- Baselines at 94b711f: `pytest python/tests/test_readme_drift.py python/tests/test_results_drift.py -q` 119 passed; `carimbo-evals results --check docs/RESULTS.md --check README.md` exits 0.

Scope rules:
- Edit only the five files in `files_modified`. Do not touch STATE.md, any VERIFICATION, REVIEW or SUMMARY file, or the phase 5 to 7 ledgers (those are point-in-time records or orchestrator-owned).
- In the ledgers change only the lines named in Task 1. LF line endings.
</context>

<tasks>

<task type="tracer">
  <name>Task 1 (tracer): mark the seven findings fixed in the four ledgers, commit, and prove the reconcile keeps them</name>
  <files>.planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md, .planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md, .planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md, .planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md</files>
  <precondition>The reconcile script exists at /tmp/claude-1000/-home-tarci-projects-carimbo/4fbc0d59-9237-4c20-ac35-c4a6b6179d1d/scratchpad/disp.sh (a session scratchpad file, outside the repo); if it is missing, stop and report it rather than reconstructing it.</precondition>
  <read_first>
    - .planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md (whole file, 103 lines)
    - .planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md (whole file)
    - .planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md (whole file)
    - .planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md (whole file)
  </read_first>
  <action>
Edit each ledger with the Edit tool. Each finding gets two edits: in the YAML frontmatter, the `    disposition:` line directly under its `  - id: <ID>` entry (two lines below it, after `severity:`) becomes `    disposition: fixed`; in the markdown table, its row becomes exactly the line given below. Then the ledger's `open:` line gets the new count. Leave every `title:` value, every severity, every other row, `titles: json`, `total:` and `recorded:` exactly as they are: the reconcile matches titles against the review file and ignores `recorded:`.

01 (`.planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md`):
- WR-07 frontmatter entry to `fixed`; table row becomes `| WR-07 | warning | fixed | phase 05 review fix IN-05 (f3a5007) |` (WR-07 is in the current 01-REVIEW.md, so no marker).
- WR-04 frontmatter entry to `fixed`; table row becomes `| WR-04 | warning | fixed | quick 261203-upp (21c4a29) (not in the current review) |`.
- `open: 12` becomes `open: 10`.

02 (`.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md`):
- WR-03 frontmatter entry to `fixed`; table row becomes `| WR-03 | warning | fixed | plan 03-06 (f99158c) (not in the current review) |`.
- WR-06 frontmatter entry to `fixed`; table row becomes `| WR-06 | warning | fixed | quick 261203-upp (21c4a29) (not in the current review) |`.
- WR-04 is only partly fixed: leave its entry and row as they are.
- `open: 14` becomes `open: 12`.

03 (`.planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md`):
- WR-01 frontmatter entry to `fixed`; table row becomes `| WR-01 | warning | fixed | quick 261203-upp (884b43c) (not in the current review) |`.
- WR-05 frontmatter entry to `fixed`; table row becomes `| WR-05 | warning | fixed | quick 261203-upp (01b2511) (not in the current review) |`.
- `open: 8` becomes `open: 6`.

04 (`.planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md`):
- WR-01 frontmatter entry to `fixed`; table row becomes `| WR-01 | warning | fixed | quick 261203-upp (21c4a29) |` (WR-01 is in the current 04-REVIEW.md, so no marker). Careful: the 03 ledger also has a WR-01 row; edit each in its own file.
- `open: 12` becomes `open: 11`.

The Source style follows the existing fixed rows of these ledgers (`01-14 cc0f7a2 bc6a4fb`, `plan 02-11 (644a23d, 4d40ce9)`): who fixed it, then the commit. The marker placement matches how the reconcile renders carried rows (the 07 ledger's `07-REVIEW-FIX.md (not in the current review)`).

Before committing, run the content gates of the verify command (everything before the line that compares the ledgers with HEAD) and `git diff --shortstat 94b711f -- <the four ledgers>`, which must print `4 files changed, 18 insertions(+), 18 deletions(-)`.

Then commit the four ledgers, and only them: `docs(quick-261203-vbz): mark seven fixed review findings in the phase 1 to 4 ledgers`. This commit must exist before the reconcile runs, because the reconcile commits a ledger that differs from HEAD under its own `docs(NN): record code review disposition` message. The verify command enforces it: it stops while any ledger differs from HEAD.

Then run the verify command. It runs the reconcile block of `~/.claude/gsd-core/workflows/execute-phase/steps/code-review-disposition.md`, extracted verbatim to the scratchpad path in the precondition; it is named by that absolute path because it is a GSD workflow block, not a file of this repo. Expect four `Code review disposition unchanged: N of M finding(s) open` lines (10 of 17, 12 of 15, 6 of 8, 11 of 12) and no new commit. If a run rewrites a ledger and HEAD moves, do not amend, revert or squash: report the follow-up commit's hash and its full diff (`git show <hash>`) in the SUMMARY, together with which dispositions it changed, and treat any disposition that is no longer `fixed` as a failure.
  </action>
  <verify>
    <automated>bash -c 'set -u; L1=.planning/phases/01-walking-skeleton/01-REVIEW-DISPOSITION.md; L2=.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md; L3=.planning/phases/03-replayable-runs/03-REVIEW-DISPOSITION.md; L4=.planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md; rc=0; chk() { grep -Fxq "$2" "$1" || { echo "FAIL: $1 lacks: $2"; rc=1; }; }; chk $L1 "| WR-07 | warning | fixed | phase 05 review fix IN-05 (f3a5007) |"; chk $L1 "| WR-04 | warning | fixed | quick 261203-upp (21c4a29) (not in the current review) |"; chk $L1 "open: 10"; chk $L2 "| WR-03 | warning | fixed | plan 03-06 (f99158c) (not in the current review) |"; chk $L2 "| WR-06 | warning | fixed | quick 261203-upp (21c4a29) (not in the current review) |"; chk $L2 "| WR-04 | warning | open | - (not in the current review) |"; chk $L2 "open: 12"; chk $L3 "| WR-01 | warning | fixed | quick 261203-upp (884b43c) (not in the current review) |"; chk $L3 "| WR-05 | warning | fixed | quick 261203-upp (01b2511) (not in the current review) |"; chk $L3 "open: 6"; chk $L4 "| WR-01 | warning | fixed | quick 261203-upp (21c4a29) |"; chk $L4 "open: 11"; for p in "$L1 7" "$L2 3" "$L3 2" "$L4 1"; do set -- $p; n=$(grep -cx "    disposition: fixed" "$1"); [ "$n" = "$2" ] || { echo "FAIL: $1 has $n fixed entries, expected $2"; rc=1; }; done; s=$(git diff --shortstat 94b711f -- $L1 $L2 $L3 $L4) || { echo "FAIL: git diff --shortstat failed"; exit 1; }; case "$s" in *"4 files changed, 18 insertions(+), 18 deletions(-)"*) ;; *) echo "FAIL: ledgers differ from 94b711f by: $s"; rc=1;; esac; [ "$rc" = 1 ] && exit 1; git diff --quiet HEAD -- $L1 $L2 $L3 $L4 || { echo "STOP: a ledger differs from HEAD; commit the ledgers first, the reconcile commits a dirty ledger under its own message"; exit 1; }; H=$(git rev-parse HEAD); D=/tmp/claude-1000/-home-tarci-projects-carimbo/4fbc0d59-9237-4c20-ac35-c4a6b6179d1d/scratchpad/disp.sh; for e in "01 01-walking-skeleton 10 17" "02 02-validated-extraction 12 15" "03 03-replayable-runs 6 8" "04 04-synthetic-dataset 11 12"; do set -- $e; out=$(PHASE_DIR="$PWD/.planning/phases/$2" PHASE_NUMBER=$1 bash "$D" 2>&1); printf "%s\n" "$out"; printf "%s\n" "$out" | grep -Fq "Code review disposition unchanged: $3 of $4 finding(s) open" || { echo "FAIL: reconcile of $2 did not report unchanged $3 of $4"; rc=1; }; done; [ "$(git rev-parse HEAD)" = "$H" ] || { echo "FAIL: the reconcile created a commit:"; git show --stat HEAD; rc=1; }; echo "exit=$rc"; exit $rc'</automated>
  </verify>
  <acceptance_criteria>
    - Exact rows present (`grep -Fxc` per row): 01 WR-07 row [HEAD=0 EXPECT==1 @94b711f], 01 WR-04 row [HEAD=0 EXPECT==1 @94b711f], 02 WR-03 row [HEAD=0 EXPECT==1 @94b711f], 02 WR-06 row [HEAD=0 EXPECT==1 @94b711f], 03 WR-01 row [HEAD=0 EXPECT==1 @94b711f], 03 WR-05 row [HEAD=0 EXPECT==1 @94b711f], 04 WR-01 row [HEAD=0 EXPECT==1 @94b711f]
    - 02 WR-04 row unchanged, `grep -Fxc '| WR-04 | warning | open | - (not in the current review) |'` on the 02 ledger [HEAD=1 EXPECT==1 @94b711f GUARD MUTATION: setting 02 WR-04 to fixed turns it red]
    - `grep -Fxc 'open: N'` with the new N: 01 `open: 10` [HEAD=0 EXPECT==1 @94b711f], 02 `open: 12` [HEAD=0 EXPECT==1 @94b711f], 03 `open: 6` [HEAD=0 EXPECT==1 @94b711f], 04 `open: 11` [HEAD=0 EXPECT==1 @94b711f]
    - Frontmatter entries marked fixed, counted with `grep -cx` on the indented disposition line: 01 [HEAD=5 EXPECT==7 @94b711f], 02 [HEAD=1 EXPECT==3 @94b711f], 03 [HEAD=0 EXPECT==2 @94b711f], 04 [HEAD=0 EXPECT==1 @94b711f]
    - `git diff --shortstat 94b711f -- <four ledgers>` contains `4 files changed, 18 insertions(+), 18 deletions(-)` [HEAD=absent EXPECT==present @94b711f]
    - The reconcile prints `Code review disposition unchanged: 10 of 17 finding(s) open` for 01, `12 of 15` for 02, `6 of 8` for 03 and `11 of 12` for 04 [HEAD=absent EXPECT==present @94b711f], and HEAD after the four runs equals HEAD before them. Measured on scratch copies of the 94b711f ledgers, the reconcile prints 12 of 17, 14 of 15, 8 of 8 and 12 of 12.
  </acceptance_criteria>
  <done>The seven findings are `fixed` in frontmatter and table with a commit-citing Source, the open counts are 10, 12, 6 and 11, the ledger commit exists, and the reconcile reports all four ledgers unchanged without creating a commit (or any follow-up commit is reported in the SUMMARY with its diff).</done>
</task>

<task type="auto">
  <name>Task 2: restate the two README review-status sentences to match the ledgers</name>
  <files>README.md</files>
  <read_first>
    - README.md (lines 346 to 358: the `### Verification and UAT` list)
  </read_first>
  <action>
Edit two sentences of the `### Verification and UAT` list in README.md with the Edit tool; change nothing else.

1. In the Phase 4 bullet (it starts `- Phase 4: verification passed`, line 352), the code-review sentence currently ends by saying every one of the 12 findings is open, with the link to the 04 ledger. Rewrite that sentence so it reads exactly: The code review ([`04-REVIEW.md`](.planning/phases/04-synthetic-dataset/04-REVIEW.md)) found 0 critical issues, 4 warnings and 8 info findings. WR-01 is fixed (quick task 261203-upp, commit 21c4a29), and the other 11 stay open in [`04-REVIEW-DISPOSITION.md`](.planning/phases/04-synthetic-dataset/04-REVIEW-DISPOSITION.md). Keep the sentence after it (`One of them, IN-07, ...`) unchanged; IN-07 is among the 11 still open.

2. Replace the whole last bullet of that list (it starts `- Open review warnings` and links `02-REVIEW-DISPOSITION.md`, line 357) with exactly: - Phase 2 review warnings WR-01, WR-02, WR-04 and WR-05 stay open in [`02-REVIEW-DISPOSITION.md`](.planning/phases/02-validated-extraction/02-REVIEW-DISPOSITION.md), and WR-03 and WR-06 are fixed. An export recipient's UF `EX` is still flagged `UF_UNKNOWN`: the first Phase 2 review reported it as WR-02, and the 02-13 re-review reused that id for another finding.

Why the second sentence of bullet 2: the old bullet tied the UF `EX` example to the 02 ledger, which no longer lists it (the re-review reused the id); the behaviour itself is still in code (`Identifiers.UfCodes` has no `EX`, `CheckUf` flags `recipient.uf`), so it stays as a stated limitation without the false ledger link.

Commit README.md only: `docs(quick-261203-vbz): README states the review findings fixed in quick 261203-upp`.
  </action>
  <verify>
    <automated>bash -c 'rc=0; ! grep -q "info findings, all open in" README.md || { echo "FAIL: Phase 4 sentence still says all open"; rc=1; }; ! grep -q "WR-02 to WR-06" README.md || { echo "FAIL: old Phase 2 range still present"; rc=1; }; grep -Fq "WR-01 is fixed (quick task 261203-upp, commit 21c4a29), and the other 11 stay open in" README.md || { echo "FAIL: new Phase 4 sentence missing"; rc=1; }; grep -Fq "Phase 2 review warnings WR-01, WR-02, WR-04 and WR-05 stay open in" README.md || { echo "FAIL: new Phase 2 bullet missing"; rc=1; }; exit $rc' && devenv shell -- uv run --project python pytest python/tests/test_readme_drift.py python/tests/test_results_drift.py -q && devenv shell -- uv run --project python carimbo-evals results --check docs/RESULTS.md --check README.md</automated>
  </verify>
  <acceptance_criteria>
    - `grep -c 'info findings, all open in' README.md` [HEAD=1 EXPECT==0 @94b711f]
    - `grep -c 'WR-02 to WR-06' README.md` [HEAD=1 EXPECT==0 @94b711f]
    - `grep -Fc 'WR-01 is fixed (quick task 261203-upp, commit 21c4a29), and the other 11 stay open in' README.md` [HEAD=0 EXPECT==1 @94b711f]
    - `grep -Fc 'Phase 2 review warnings WR-01, WR-02, WR-04 and WR-05 stay open in' README.md` [HEAD=0 EXPECT==1 @94b711f]
    - passed count of `pytest python/tests/test_readme_drift.py python/tests/test_results_drift.py -q` [HEAD=119 EXPECT==119 @94b711f GUARD MUTATION: removing the README link to a VERIFICATION file turns it red]
    - exit status of `carimbo-evals results --check docs/RESULTS.md --check README.md` [HEAD=0 EXPECT==0 @94b711f GUARD MUTATION: editing a figure inside a results block turns it red]
    - `git diff --numstat 94b711f -- README.md` prints `2`, `2`, `README.md` (two lines changed) [HEAD=absent EXPECT==present @94b711f]
  </acceptance_criteria>
  <done>The Phase 4 bullet says WR-01 is fixed and 11 findings stay open; the Phase 2 bullet names WR-01, WR-02, WR-04 and WR-05 as open and WR-03 and WR-06 as fixed; the drift tests and the results check pass; README.md is committed alone.</done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| hand-edited ledger → GSD reconcile gate | the gate re-reads hand-set dispositions on every review run and may rewrite or commit the ledger |
| scratchpad script → repository | a shell script outside the repo runs with write and commit access to the four ledgers |
| README.md → external reviewer | public claims about which review findings are fixed |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-261203-08 | Repudiation | ledger rows set to `fixed` | medium | mitigate | each Source cell names the fixing commit; the plan's verification checks that each of f3a5007, 21c4a29, f99158c, 884b43c and 01b2511 is an ancestor of HEAD and changes the file its finding names; 02 WR-04 (partly fixed) is held `open` by an explicit gate |
| T-261203-09 | Tampering | reconcile auto-commit | medium | mitigate | the Task 1 verify refuses to run the reconcile while any ledger differs from HEAD, so a hand edit cannot land under the gate's `record code review disposition` message; HEAD must be unchanged after the four runs, otherwise the follow-up commit and its diff go into the SUMMARY |
| T-261203-10 | Tampering | out-of-repo `disp.sh` | low | accept | session-private scratchpad file, a verbatim extraction of the installed workflow's reconcile block; it writes only the named ledger and commits it with `--files`; the HEAD-unchanged check surfaces any write |
| T-261203-11 | Repudiation | README review-status claims | low | mitigate | Task 2 restates the two sentences to match the ledgers exactly; positive and negative grep gates plus `test_readme_drift.py` and `results --check` |
| T-261203-12 | Information disclosure | commands run | low | accept | no provider key is read or needed, no paid step runs, and the edited files hold only finding ids, titles and commit hashes |
| T-261203-SC | Tampering | npm/pip/cargo installs | low | accept | no package is added or installed; the verification uses the committed lock through `uv run` |
</threat_model>

<verification>
Run from the checkout root after both tasks:

- Cited commits are real and relevant (exits 0, measured at 94b711f): `bash -c 'rc=0; for p in f3a5007:python/src/carimbo_evals/grader.py 21c4a29:python/src/carimbo_datagen/cli.py 21c4a29:justfile 21c4a29:python/src/carimbo_datagen/dataset.py f99158c:python/src/carimbo_evals/runner.py 884b43c:dotnet/src/Carimbo.Llm/Cache/LlmCacheStore.cs 01b2511:python/src/carimbo_evals/summary.py; do h=${p%%:*}; f=${p#*:}; git merge-base --is-ancestor $h HEAD && [ -n "$(git diff-tree --no-commit-id --name-only -r $h -- $f)" ] || { echo "FAIL $h $f"; rc=1; }; done; exit $rc'`
- Only the planned files changed: `git diff --name-only 94b711f HEAD -- . ':!.planning/quick' ':!.planning/STATE.md'` lists exactly the four ledgers and README.md (empty at 94b711f).
- The Task 1 verify command, re-run at the end, still prints the four `unchanged` lines and `exit=0`.
- `devenv shell -- uv run --project python pytest python/tests/test_readme_drift.py -q` passes (the orchestrator's required check; also covered by the Task 2 verify).
- No provider key, no paid step, no code change.
</verification>

<success_criteria>
- 01: WR-07 and WR-04 `fixed`, open 10 of 17. 02: WR-03 and WR-06 `fixed`, WR-04 `open`, open 12 of 15. 03: WR-01 and WR-05 `fixed`, open 6 of 8. 04: WR-01 `fixed`, open 11 of 12.
- The reconcile reports the four ledgers unchanged after the ledger commit, with no follow-up commit (or one reported in the SUMMARY with its diff).
- README.md matches the ledgers for the Phase 4 and Phase 2 review status; the drift tests and the results check pass.
- Two commits: the ledgers, then README.md.
</success_criteria>

<output>
Create `.planning/quick/261203-vbz-mark-seven-fixed-review-findings-in-the-/261203-vbz-SUMMARY.md` when done, including the four reconcile output lines verbatim and the hash of any commit the reconcile created.
</output>
