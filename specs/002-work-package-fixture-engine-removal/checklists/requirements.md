# Requirements quality checklist: Remove the work-package fixture transaction engine

**Purpose**: Confirm #86 requirements are unambiguous, traceable, testable and preserve adjacent contracts.
**Created**: 2026-12-15
**Feature**: [spec.md](../spec.md)

## Completeness and clarity

- [x] CHK001 The specification states removal of every named transaction-engine responsibility (mutation timing/pacing, concurrent comment jobs, phase operation ids, journal, uncertain-write discovery/reconstruction, resume/recovery) and forbids wrapping/replacement.
- [x] CHK002 Read-only evidence classes (parser, layout, source provenance, citation, rendering, typed failures) are distinguished from live GitHub contract proofs, with authentic recorded input and fail-loud behavior specified.
- [x] CHK003 Live GitHub contract classes (real >100-comment pagination, native relationships, publication freshness, read-only/forbidden-write trace) are named as required live proofs that captured input cannot substitute for.
- [x] CHK004 One long-lived marked fixture has stable identity `{owner}/itree-work-package-fixture`, verified default `main` commit with minimal governing files, fixed base data including 101 ordered comments with known body+labels and small/large/invalid harness issues, create-only-if-absent verified marker ownership via existing helpers/client, never routine deletion, serialized mid-page body/label restore/verify, and per-run uniquely marked owned proof object cleanup with exact named methods/verified absence or terminal state; failure leaves fixture/evidence inspectable.
- [x] CHK005 Interrupted/uncertain writes have concrete live design: `GithubApi.create_planned_milestone` real write with forwarding substitute-`gh` delay/no-status timeout hook causing `GithubIndeterminateError`, independent live `list_milestones` readback by unique marker establishing actual presence/absence, indeterminate classification assertion (never confirmed/rejected), `delete_milestone` cleanup verified absence, no journal/scheduler/recovery.
- [x] CHK006 Recorded read-only boundary reuses/extends existing `GhBoundary` substitute-`gh` on PATH plus HTTP(S) URL-preserving capture/interception map preserving authentic original URLs/status/headers/bytes without rewriting fixture bodies, fails loudly on missing/unexpected request, and records the policy exception/invariant/boundary proof; external references and local WORKFLOWS line are cited accurately.
- [x] CHK007 Every owner acceptance criterion maps to a functional requirement and observable success criterion (FR-001..FR-007, SC-001..SC-006), including complete failure-class placement recorded vs live.
- [x] CHK008 Preserved boundaries are explicit: `test_cross_repo_move.py`, permanent scratch anchors, #84 marker/filter/exclusion, #85 separate test-count goal, production mutation-outcome tests.
- [x] CHK009 Missing/unexpected recorded request, marker/identity/base mismatch, failed/uncertain live write, owned cleanup and long-lived fixture reuse edge cases are stated without inventing unrequested behavior.
- [x] CHK010 The plan's three task units are ordered with real prerequisites and acceptance checks; docs changes are included and no replacement engine is authorized.
