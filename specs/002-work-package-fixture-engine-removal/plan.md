# Implementation Plan: Remove the work-package fixture transaction engine

**Branch**: `002-work-package-fixture-engine-removal` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)
**Input**: [Feature specification](spec.md), owner issue [#86](https://github.com/dzackgarza/itree/issues/86), starting revision `aa08ea5a19c1f3ed403878f35b7e1f4553b4c2fd`.

## Summary

Delete the provisioning workflow engine embedded in
`tests/fixtures/work-package/setup.py` and `tests/conftest.py`. Separate test
evidence by boundary: versioned authentic captured GitHub/external responses
replayed through the existing `GhBoundary` substitute-`gh` pattern plus an
HTTP(S) URL-preserving interception boundary (stdlib proxy/test-CA as needed) for
read-only parser/layout/source-provenance/citation/rendering/failure cases; one small long-lived marker-owned fixture
(`{owner}/itree-work-package-fixture`, fixed base including 101-comment pagination
issue) reused by live pagination/relationship/publication/read-only and uncertain-
write proofs with only uniquely owned per-run proof objects created/cleaned through
existing GitHub client/`gh` operations. Preserve every existing distinct failure
class, #84 marker/filter/anchors, #85's separate test-count goal, production
mutation tests and `test_cross_repo_move.py`.

## Technical Context

**Language/Version**: Python 3.14+, existing pytest 9 / pydantic / Cyclopts /
NetworkX / `gh` CLI; no new runtime dependency.
**Primary Dependencies**: reuse/extend `tests/test_gh_transport.py::GhBoundary`
substitute-`gh`-on-`PATH` pattern (#63 exception) and HTTP(S) URL-preserving
interception boundary (stdlib proxy/test-CA as needed) for captured external
responses; existing `itree.github` marker helpers
(`fixture_repo_create_args`, `verify_fixture_marker`) and `GithubApi`/`gh` client
boundary. Policy-exception record for `POLICY.NO_MOCK_PROOF`: owner #86 requests
authentic captured real responses for read-only cases; invariant is verbatim
captured responses with provenance and fail-loud missing/unexpected requests; real
CLI/library code executes and live contracts stay live.
**Storage**: versioned recorded fixtures under
`tests/fixtures/work-package/recorded/` with manifest provenance (external URLs
preserved through capture mapping, no rewriting); one long-lived marked fixture
repository `{owner}/itree-work-package-fixture` with initial main commit/governing
files, fixed issues incl 101-comment pagination issue/body+labels; small per-run
uniquely marked owned proof comments/milestones; one minimal live-mutation
serialization primitive retained in `live.py` (fcntl lock or enforced sequential
non-xdist live execution) for serialized temporary mid-page edits;
exact REST DELETE cleanup methods; no local journal/cursor/operation-id/recovery
state; `test_harness.py` per-session fresh repo fixture removed.
**Testing**: focused `just test-file ...` recorded/local selections; required small
live GitHub contract selection in maintained acceptance (fails explicitly on
missing auth/fixture); existing production mutation tests.
**Target Platform**: Linux development host with Python/uv and authenticated `gh`
for live contracts.
**Project Type**: Python CLI/library with test fixtures.
**Constraints**: no transaction engine/replacement engine; no new fake-project
generator/generic recorded reader; no broad suite for recorded cases; preserve
existing behavior and contracts.
**Scale/Scope**: fixture support, conftest, affected test files, one existing
client helper for owned cleanup if needed, docs.

## Constitution Check

| Gate | Decision |
| --- | --- |
| NS-003 traceable evidence | Each failure class maps to recorded or live assertion; capture provenance and live readback establish evidence. |
| I/II GitHub owns live state | Long-lived marked fixture + existing client operations; recorded data only for read-only behavior. |
| III observable changes | Direct client writes, actual remote readback and owned cleanup; no hidden journal/resume success. |
| IV original acceptance | Preserve all #86 acceptance criteria, #84 marker/exclusion/anchors, #85 separation, cross-repo proof. |
| V Spec Kit workflow | Native run `b8d7e174` owns spec/plan/tasks; independent review required. |
| Tests and measurements | Recorded cases no live repo/credentials; live contract required in maintained boundary; focused process bound existing 60s; no broad edit-loop suites. |

## Project Structure

### Documentation (this feature)

```text
specs/002-work-package-fixture-engine-removal/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
tests/fixtures/work-package/
├── setup.py                 # replaced by small one-time base capture/provision helper; transaction engine deleted
├── live.py                  # long-lived marked fixture discover/verify/create-if-absent + per-run owned proof helper using existing client
├── replay.py                # extends GhBoundary substitute gh + HTTP(S) URL-preserving interception; versioned recorded responses; fail loud
├── recorded/                # versioned authentic captured responses + provenance manifest
└── README.md                # updated recorded/long-lived fixture contract and commands

tests/
├── conftest.py              # minimal fixture lifecycle only; no controller/journal/pacing/verification engine
├── test_work.py             # read-only recorded cases; live contracts + uncertain-write proof
├── test_harness.py          # harness cases use recorded/local inputs; live only where required
├── test_harness_acceptance.py # existing opt-in native acceptance path preserved/connected
├── test_work_package_pacing.py # deleted with pacing engine
├── test_controller_namespace.py # deleted with controller namespace machinery
└── controller_probe/        # deleted with controller machinery

src/itree/models.py          # remove test-only FixtureState if no production caller remains
src/itree/github.py          # only if needed: existing-client method for owned proof cleanup (e.g. delete comment) following existing client pattern
README.md                    # authoritative dev/fixture docs updated
```

**Structure Decision**: Keep product/CLI paths unchanged; put test helpers under
`tests/fixtures/work-package/`. Reuse existing `GhBoundary`/substitute-`gh` and
existing marker/client ownership; do not add a generic fixture SDK, scheduler or
fake-project manager.

## Phase 0. Research decisions

[research.md](research.md) records inspected symbols/line counts, the complete
failure-class placement (recorded vs live vs live uncertain-write), the existing
`GhBoundary` pattern and #63 policy exception, and concrete long-lived fixture
identity/create/reuse/refresh/cleanup rules. Key decisions:

- Read-only recorded boundary extends `GhBoundary` substitute-`gh` on `PATH` with
  versioned real captured responses and HTTP(S) URL-preserving interception; missing/
  unexpected request fails; provenance records fixture slug/refs/revision/date/command.
- Long-lived live fixture is `{authenticated-owner}/itree-work-package-fixture`,
  marked with #84 description and verified exact identity/description before use;
  created only if absent via existing marker/`gh`/`GithubApi` sequence; persists
  fixed minimal data including 101 ordered comments; never routinely deleted.
- Per-run live contract creates/cleans only uniquely marked owned proof objects via
  existing client operations and verified absence; failure leaves fixture/evidence.
- Uncertain-write live proof performs one real write in a child process whose
  client outcome is interrupted/timed out after dispatch, independently reads back
  actual GitHub state by unique marker, asserts indeterminate classification and
  owned cleanup; no journal/scheduler/recovery.
- Delete pacing/scheduler/journal/operation ids/concurrent jobs/recovery/resume and
  controller machinery/self-tests; keep production mutation outcome tests.

## Phase 1. Design and delivery sequence

Tasks and commit units are ordered in [tasks.md](tasks.md):

1. **T001 — recorded read-only boundary.** Add versioned authentic captures
   (including harness small/large/invalid work-package inputs), provenance manifest
   and `replay.py` extending `GhBoundary` with HTTP(S) URL-preserving interception
   and provenance manifest (slug/refs/revision/date/command); move read-only work-package
   cases in `tests/test_work.py` off live provisioning with complete failure-class
   mapping; preserve `test_work.py` symbols selected by
   `test_harness.py::test_harness_only_gate` or update that gate selection in the
   same unit. Acceptance: recorded selection runs without `gh` credentials/repo
   creation, fails on uncaptured requests, reproduces exact baseline outputs for
   mapped classes; gate selection resolves; no transaction engine added.
2. **T002 — long-lived live fixture, uncertain-write proof and engine removal.**
   Replace `setup.py` engine with small one-time base helper + `live.py` stable
   fixture identity/verify/create-if-absent/reuse/owned-object cleanup; base
   includes initial main commit/minimal governing files, fixed issues incl
   101-comment pagination body+labels and small/large/invalid harness issues;
   implement serialized mid-page restore and live pagination/relationship/
   publication/read-only and uncertain-write `create_planned_milestone` +
   forwarding substitute-`gh` timeout/readback/`delete_milestone` proofs; remove
   transaction engine/controller machinery/self-tests and unused `FixtureState`;
   delete `test_harness.py` per-session fresh-repo fixture (non-live recorded/local
   including recorded harness small/large/invalid inputs; live freshness/slow-URL
   fixed issues + temporary proof comments); update `test_harness_only_gate`
   controller-namespace assertions to the simplified no-live-repository lifecycle;
   update `test_harness_acceptance.py` imports/use of removed fixture/helper symbols
   to the new long-lived live helper while preserving `external_watchdog`; delete
   pacing/controller tests. Acceptance: source scan finds no removed engine or
   per-session/per-run fresh repo; repeated live run reuses same marked fixture,
   never deletes it, verifies base/owned cleanup/mid-page restoration; uncertain
   write readback/classification passes; cross-repo/#84/production tests remain.
3. **T003 — failure-class verification and authoritative docs.** Update README and
   fixture README; complete failure-class map verification and #84/#85/cross-repo
   preservation check. Acceptance: docs match delivered architecture; every
   existing distinct failure class has recorded or live proof; focused checks pass.

#86 completion does not require #85's count reduction; #85's implementation tasks
declare dependency on this feature's boundary where consumed.

## Complexity Tracking

No complexity violations. The plan removes a large engine and adds only reused
`GhBoundary`/HTTP(S) URL-preserving replay helpers plus a small marker-owned live fixture helper
and its owned-object cleanup; all required by owner acceptance.
