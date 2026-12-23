# Requirements quality checklist: Reduce maintained work-package and native-harness tests

**Purpose**: Confirm #85 (and shared #86 boundary) requirements are measurable, preserve every distinct failure class and do not weaken real GitHub or #84 contracts.
**Created**: 2026-12-15
**Feature**: [spec.md](../spec.md)

## Measurability and coverage

- [x] CHK001 Baseline test function/case and fixture-machinery counts are measured and target is bounded as ≤5 functions, ≤6 collected cases AND ≤12 named maintained end-to-end scenarios total; table rows count and copied-matrix loops are forbidden.
- [x] CHK002 Every baseline `test_work.py` and `test_harness.py` function has an explicit row in the failure-class map naming its grouped surviving scenario and real-boundary assertion.
- [x] CHK003 Read-only recorded cases, long-lived marked live fixture contracts (including real uncertain-write readback) and local installer/process/evidence cases are separated by what each can actually prove.
- [x] CHK004 The maintained live contract suite is required in CI/milestone and fails explicitly on missing prerequisite; only expensive external native-model harness acceptance is opt-in.
- [x] CHK005 The native harness acceptance path is required to be extended with packaged-CLI read/produce/consume/interrupt/recover across issue-shape, source-relationship, interruption-boundary and changed-input variants, independent content/provenance checks, and failed-read/premature-package/forbidden-write distinctions; existing acceptance file description is accurate.
- [x] CHK006 Shared #86 boundary is explicit: transaction engine/controller removal, recorded authentic replay reusing GhBoundary pattern, one long-lived marked fixture with owned proof cleanup, no replacement fake-project manager/scheduler, engine-absence verification.
- [x] CHK007 Preserved non-negotiable contracts are explicit: `test_cross_repo_move.py` unchanged, persistent anchors/#84 marker/filter unchanged, production mutation tests remain, fixture machinery counts recorded as decreased.
- [x] CHK008 Edge cases and task units/prerequisites cover matrix-loop avoidance, live-vs-recorded limits, pure selection no-fixture behavior, opt-in prerequisite reporting, native variants, #86 boundary verification, and docs/count updates (FR-001..FR-008, SC-001..SC-006).
