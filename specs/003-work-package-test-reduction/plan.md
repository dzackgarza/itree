# Implementation Plan: Reduce maintained work-package and native-harness tests

**Branch**: `003-work-package-test-reduction` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)
**Input**: [Feature specification](spec.md), owner issues [#85](https://github.com/dzackgarza/itree/issues/85) and [#86](https://github.com/dzackgarza/itree/issues/86), starting revision `aa08ea5a19c1f3ed403878f35b7e1f4553b4c2fd`.

## Summary

Reduce `tests/test_work.py` + `tests/test_harness.py` from 33 + 20 functions
(41 + 24 collected cases) to at most five test functions, six collected cases and
twelve named maintained end-to-end scenarios total, with grouped real-output
assertions (no loop copying removed matrices). Consume #86's delivered boundary:
delete the `setup.py`/`conftest.py` transaction engine (pacing/scheduler,
concurrent comment jobs, operation ids, journal, discovery/reconstruction,
recovery/resume) and `test_harness.py`'s per-session fresh-repo fixture; replay
authentic captured responses through extended `GhBoundary` substitute-`gh`/
URL-preserving local HTTP(S) interception for read-only cases; reuse one small
long-lived marked live fixture with exact owned proof cleanup for live contracts
and uncertain writes. Extend the native acceptance path with a focused
deterministic packaged-CLI journey variant check (runnable without external models)
plus the existing external-model acceptance; vary issue shape/source relationship/
interruption-boundary/changed-input; independently check content/provenance and
failed-read/premature-package/forbidden-write. Keep the small live contract suite
required at the maintained boundary (explicit prerequisite failure; only external
native-model harness acceptance stays opt-in), preserve `test_cross_repo_move.py`/
anchors/#84/production tests, and record removed test/self-test/machinery counts.

## Technical Context

**Language/Version**: Python 3.14+, pytest 9 + pytest-xdist, existing uv/just
recipes.
**Primary Dependencies**: existing itree package/tests; no new dependencies. Uses
#86's `tests/fixtures/work-package/replay.py`, `live.py`, `recorded/`; small
existing-client methods in `src/itree/github.py` (`delete_comment`,
`delete_milestone`, `set_issue_labels`) added by #86 T002 as needed.
**Storage**: versioned recorded fixtures (URL-preserving capture map); one
long-lived marked fixture `{owner}/itree-work-package-fixture` with initial main
commit/governing files, fixed issues incl 101-comment pagination issue/body+labels;
small owned proof comments/milestones; no journal/controller state.
**Testing**: focused recorded/local selections via public `just test-file`; small
live GitHub contract suite required at maintained acceptance boundary
(CI/milestone), explicit prerequisite failure; focused deterministic packaged-CLI
acceptance variant test; external native-model harness run remains explicit opt-in.
**Target Platform**: Linux development host with uv/Python 3.14; live suite needs
authenticated `gh` + marked fixture; external native harness opt-in needs provider
installations.
**Project Type**: Python CLI/library and test suite.
**Constraints**: ≤5 maintained test functions, ≤6 collected cases, ≤12 named
end-to-end scenarios across `test_work.py` + `test_harness.py`; native acceptance
adds one focused deterministic function outside that target-file count plus the
existing opt-in function; no copied-matrix loops or replacement fake-project
manager/scheduler; #86 engine absent; preserve real GitHub contracts/failure
classes; record measured focused durations for grouped install/process scenarios
and keep existing constitution 60-second rule (any slower required scenario records
its measured cause, explicit bound, and setup in the plan before delivery).
**Scale/Scope**: target tests, #86 boundary consumption/verification, native
acceptance extension, counts/docs; no unrelated production changes.

## Constitution Check

| Gate | Decision |
| --- | --- |
| NS-003 traceable evidence | Every existing distinct failure class maps to a grouped scenario/row real-boundary assertion; count/evidence records explicit. |
| I/II GitHub live state | Live pagination/mid-page edit/relationship/publication/read-only/uncertain-write proofs stay live on long-lived marked fixture; cross-repo test unchanged. |
| III observable changes | Interruption/premature/forbidden write observed via emitted output/receipts/remote+local readback; no internal flag or copied matrix loophole. |
| IV original acceptance | Preserve #85 ~10% reduction and all distinct classes; include #86 engine removal/recorded/long-lived boundary acceptance; preserve #84/cross-repo. |
| V Spec Kit workflow | Native run `49665df5` owns spec/plan/tasks; #86 tasks are qualified prerequisites where consumed. |
| Tests and measurements | Recorded/local focused cases no GitHub provisioning; required live suite explicit prerequisite failure; external native-model acceptance opt-in; measured durations for grouped install/process scenarios recorded; counts reported. |

## Project Structure

### Documentation (this feature)

```text
specs/003-work-package-test-reduction/
├── spec.md
├── plan.md
├── research.md       # baseline failure-class map, grouped scenario design, count rationale
├── data-model.md
├── quickstart.md
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
tests/test_work.py                  # ≤2 functions: recorded scenarios + live contracts/uncertain write
tests/test_harness.py               # ≤3 functions: transport, install, process/evidence/static boundaries
tests/test_harness_acceptance.py    # focused deterministic packaged-CLI variants + existing opt-in external acceptance
tests/test_cross_repo_move.py       # preserved unchanged real GitHub contract
tests/test_maintenance_repos.py     # preserved #84 marker/filter proof
tests/fixtures/work-package/recorded/ # from #86 authentic recorded input
tests/fixtures/work-package/README.md # final fixture/reduced-surface docs
README.md                           # development/fixture docs updated
ARCHITECTURE.md                     # update stale controller/deleted-test refs or mark pinned model historical
docs/architecture/README.md         # align snapshot historical status/refs
docs/architecture/model.c4          # update/remove stale controller/deleted-test refs or mark historical
docs/architecture/model.json        # regenerated/updated or marked historical
docs/architecture/source-files.csv  # regenerated/updated or marked historical
```

**Structure Decision**: Keep two target test modules with five grouped functions
and ≤12 named end-to-end scenarios total; table rows count individually as
maintained scenarios and must not reproduce the removed baseline matrix. Reuse
#86's recorded/live helpers; native acceptance stays in its existing file with one
focused deterministic packaged-CLI variant function plus existing opt-in external
model test. Preserve cross-file imports/exports: T002 preserves or updates symbols
imported by `test_harness_acceptance.py` (`fixture`, `HarnessFixture`, `_install`,
`_installer_fixture`, `_snapshot`), and T003 preserves `external_watchdog` used by
`test_harness.py`.

## Phase 0. Research decisions

[research.md](research.md) inventories every baseline function and maps it into
grouped end-to-end scenarios. Decisions:

- Bounds: ≤5 functions, ≤6 collected pytest cases, ≤12 named end-to-end scenarios
  total; scenario rows count; copied-matrix loops/1:1 renamed tables forbidden.
- Grouping collapses multiple baseline classes into shared real-output assertions
  (for example one full recorded package covers content/layout/provenance/citation/
  disposition/render/entry assertions; one live scenario covers pagination+mid-page
  edit+relationship; one live scenario covers publication+changed-live-content
  fresh-SHA/old-invocation immutability+read-only trace).
- #86 boundary verified: engine/controller/per-session harness fresh-repo fixture
  absent; recorded authentic replay; long-lived marked fixture with initial commit/
  governing files/fixed base incl 101-comment pagination; exact owned cleanup;
  live uncertain-write `create_planned_milestone` forwarding `gh` hook/readback.
- Required live contract suite at maintained acceptance boundary with explicit
  prerequisite failure; only expensive external native-model harness acceptance
  remains opt-in. T003 adds a focused deterministic packaged-CLI variant test
  (`test_packaged_cli_work_package_journey_variants`) to `test_harness_acceptance.py`
  runnable via focused recipe without external models.
- T001 updates `test_harness.py`'s `test_harness_only_gate` selection/fixture names
  to new `test_work.py` symbols at the same boundary because the gate invokes the
  removed nodeid/fixture.
- Fixture self-tests/controller removed and explicitly counted in rows: pacing
  1 function/3 cases, controller 3/3, probe 1/2 when invoked (4/6 default, 5/8
  with probe); support lines setup 2,369 + conftest 687 + README 52 = 3,108,
  plus self-test/probe lines 135 + 18 = 153, total baseline 3,261.
- Cross-repo/#84/production tests preserved; architecture docs stale references
  updated or marked historical in T003.
- Grouped install/process scenarios record measured focused durations per
  constitution; wheel/venv/specify/slow-endpoint setup measured; if a grouped
  scenario exceeds 60 s, split/prepare or record explicit measured cause/bound/
  setup in this plan before delivery.

## Phase 1. Design and delivery sequence

Tasks and commit units are ordered in [tasks.md](tasks.md):

1. **T001 — consolidate work-package scenarios and update harness gate (depends on
   #86 T001/T002/T003).** Reduce `tests/test_work.py` to ≤2 functions and grouped
   scenarios W-SUCCESS-PROVENANCE, W-LAYOUT-FAILURES, W-READ-FAILURES,
   W-DISPOSITIONS, L-PAGINATION-RELATIONSHIP (with mid-page body/label restore),
   L-PUBLICATION-NOWRITE (including changed-live-content fresh SHA/old-invocation
   immutability), L-UNCERTAIN-WRITE; update `tests/test_harness.py`
   `test_harness_only_gate` selection/fixture dependency to new symbols at this
   boundary. Acceptance: every mapped baseline work-package class asserted;
   gate passes with new selection; recorded scenarios need no credentials/repo;
   live suite required with explicit prerequisite failure; ≤2 functions.
2. **T002 — consolidate native harness tests.** Reduce `tests/test_harness.py` to
   ≤3 functions and grouped scenarios H-TRANSPORT-SUCCESS, H-TRANSPORT-FAILURE,
   H-INSTALL-PACKAGE, H-INSTALL-FAILURE, H-PROCESS-EVIDENCE-STATIC using
   recorded/local fixtures; update `test_harness_only_gate` selected harness nodeid
   to surviving function/name and ensure `test_harness_acceptance.py` imports/use
   resolve against T002's resulting `test_harness.py` boundary while preserving
   `external_watchdog`; record measured focused durations for grouped install/
   process scenarios and prepare/split or record explicit measured cause/bound/
   setup in plan.md (with justfile preparation recipe if needed) if over 60s.
   Acceptance: ≤3 functions; combined target surface ≤5 functions/≤6 cases/≤12
   named scenarios; all mapped harness classes asserted; gate selected nodeid and
   acceptance imports resolve against T002's resulting boundary and
   `external_watchdog` remains exported; local/recorded selections create no
   unrelated live fixture; durations recorded and 60-second rule satisfied/prepared.
3. **T003 — extend native acceptance, verify #86 boundary, record counts/docs.**
   Add focused deterministic `test_packaged_cli_work_package_journey_variants` in
   `tests/test_harness_acceptance.py` runnable via focused recipe without external
   models across issue-shape/source-relationship/interruption-boundary/changed-
   input variants with independent content/provenance/failed-read/premature-
   package/forbidden-write checks; preserve existing opt-in
   `test_real_native_harness_acceptance` and `external_watchdog`; verify #86
   engine/controller/per-session harness fixture absent; record explicit final
   function/case/scenario counts and removed self-test/support-line rows; update
   README/fixture README/ARCHITECTURE and
   docs/architecture/model.c4/model.json/source-files.csv/README refs or mark the
   pinned model snapshot historical to remove stale controller/deleted-test
   references. Acceptance: focused packaged-CLI variants pass lightweight across
   all four required variation dimensions (issue shape, source relationships/
   citations, interruption boundary, changed inputs between read and recovery)
   with independent content/provenance/failed-read/premature-package/forbidden-
   write checks; counts/docs/arch refs updated; #86 boundary verified; cross-repo/
   #84/production tests intact.

## Complexity Tracking

No complexity violations. The change collapses matrices and removes fixture
machinery; only compact grouped scenario organization and one focused deterministic
packaged-CLI acceptance variant function are added.
