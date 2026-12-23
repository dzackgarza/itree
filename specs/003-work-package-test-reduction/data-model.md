# Data model: reduced test evidence surface

## Failure-class map record

| Field | Meaning | Rule |
| --- | --- | --- |
| `class` | Short identifier (for example `W-LAYOUT-FAILURES`, `H-INSTALL-PACKAGE`) | Unique; covers one or more distinct baseline failure classes collapsed by grouping. |
| `baseline` | Baseline function/case names from `aa08ea5` | Complete against baseline inventory. |
| `surviving_function` | One of the ≤5 maintained functions or native acceptance path | Must exist in final file. |
| `scenario` | One of ≤12 named maintained end-to-end scenarios | Table rows count; no loop copying baseline matrix. |
| `boundary` | Recorded CLI/library, live long-lived fixture, local process/installer/evidence | Matches what evidence proves. |
| `assertion` | Exact expected content/provenance/disposition/exit/no-write/immutability | Independent expected observation, not implementation output only. |

## Count record

| Field | Meaning | Rule |
| --- | --- | --- |
| `baseline_functions` / `baseline_cases` | 53 / 65 across `test_work.py` + `test_harness.py` | Measured at `aa08ea5`. |
| `final_functions` / `final_cases` / `final_scenarios` | ≤5 / ≤6 / ≤12 in those files | Counted at delivery; scenarios/rows counted individually, no matrix loops. |
| `removed_fixture_self_tests` | Explicit rows: pacing 1 func/3 cases, controller 3 funcs/3 cases, probe 1 func/2 cases when invoked | 4 funcs/6 cases default; 5 funcs/8 cases with probe; deleted with #86 machinery; not counted toward target. |
| `fixture_machinery_lines_before/after` | Per file/total setup/conftest/README/self-tests | Record measured decrease; no replacement engine. |
| `preserved_contracts` | `test_cross_repo_move.py` 2/2, `test_maintenance_repos.py` 4/4 | Unchanged semantics/anchors. |
| `native_acceptance` | 1 focused deterministic packaged-CLI variants function + existing opt-in external native-model function | Outside the 5-function target-file count; focused function must run via focused recipe without external models. |

## Surviving functions and grouped scenarios (≤12)

- `test_work_package_recorded_cases` — `W-SUCCESS-PROVENANCE`, `W-LAYOUT-FAILURES`,
  `W-READ-FAILURES`, `W-DISPOSITIONS`.
- `test_work_package_live_contracts` — `L-PAGINATION-RELATIONSHIP` (mid-page
  body/label restore), `L-PUBLICATION-NOWRITE` (publication + changed-live-content
  fresh SHA/old-invocation immutability + read-only trace), `L-UNCERTAIN-WRITE`
  (long-lived marked fixture, exact owned cleanup, real remote readback).
- `test_harness_work_transport_boundaries` — `H-TRANSPORT-SUCCESS`,
  `H-TRANSPORT-FAILURE` (includes updated `test_harness_only_gate` selection in
  T001).
- `test_harness_install_boundaries` — `H-INSTALL-PACKAGE`, `H-INSTALL-FAILURE`.
- `test_harness_process_evidence_boundaries` — `H-PROCESS-EVIDENCE-STATIC`
  (measured focused duration/preparation recorded; split/prepare or explicit
  measured bound if over 60s).
- `tests/test_harness_acceptance.py` — focused deterministic
  `test_packaged_cli_work_package_journey_variants` (issue-shape/source-relationship/
  interruption-boundary/changed-input variants; independent content/provenance/
  failed-read/premature-package/forbidden-write checks) plus preserved opt-in
  `test_real_native_harness_acceptance`/`external_watchdog` export.

Maintained live contract suite (`L-*` scenarios) is required at the maintained
acceptance boundary with explicit prerequisite failure; only external native-model
harness acceptance stays opt-in.
