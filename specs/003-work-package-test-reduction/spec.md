# Feature Specification: Reduce maintained work-package and native-harness tests

**Feature Branch**: `003-work-package-test-reduction`
**Created**: 2026-12-15
**Status**: Draft
**Input**: Owning work unit [dzackgarza/itree#85](https://github.com/dzackgarza/itree/issues/85) and the accepted product design in the private run `49665df5`.
**Baseline revision**: `aa08ea5a19c1f3ed403878f35b7e1f4553b4c2fd`

This feature advances NS-003 by making the evidence surface smaller while keeping
each distinct failure class observable. It consumes the recorded-input and small
live-fixture boundary established by #86 and preserves #84's fixture exclusion,
`test_cross_repo_move.py`'s real GitHub contract and production behavior.

## Current state (measured at `aa08ea5`)

| Surface | Files | Test functions | Collected cases |
| --- | --- | ---: | ---: |
| Work package | `tests/test_work.py` (1,406 lines) | 33 | 41 |
| Native harness | `tests/test_harness.py` (1,516 lines) | 20 | 24 |
| **Target maintained surface** | `tests/test_work.py` + `tests/test_harness.py` | **53** | **65** |
| Fixture self-tests deleted with removed machinery | `tests/test_work_package_pacing.py` (1 function / 3 cases), `tests/test_controller_namespace.py` (3 functions / 3 cases); `tests/controller_probe/shared_execution.py` (1 function / 2 cases when invoked) | 4 default / 5 with probe | 6 default / 8 with probe |
| Fixture machinery | `tests/fixtures/work-package/setup.py` 2,369 lines, `tests/conftest.py` 687 lines, fixture README 52 lines | n/a | n/a |
| Existing native acceptance path | `tests/test_harness_acceptance.py` (850 lines) | 1 | 1 opt-in |
| Preserved real contracts | `tests/test_cross_repo_move.py` (2 functions / 2 cases), `tests/test_maintenance_repos.py` (4 functions / 4 cases) | 6 | 6 |

Ten percent of 53 functions is 5.3 and of 65 collected cases is 6.5. The target is
at most five maintained test functions, at most six collected cases, and at most
twelve named maintained end-to-end scenarios total across `tests/test_work.py` and
`tests/test_harness.py` combined (stricter than ~10%: 5/53 = 9.4%, 6/65 = 9.2%).
Named scenarios group related failure classes through shared real output
assertions so the maintained surface genuinely shrinks; table rows/scenarios count
and a loop enumerating the removed baseline matrices is forbidden. Fixture
self-tests are deleted rather than counted. The single existing opt-in native
acceptance test is not used to dilute the count.

The baseline matrices cover parser/layout, citation/source provenance, rendering,
public CLI failures, live GitHub pagination/relationship/publication/read-only
state, harness-work streaming/interruption/integrity, installer lifecycle and
collisions, watchdog/process cleanup, evidence hashing/comparison, extension
packaging, static type errors and fixture-lifecycle meta-behavior. `#86` provides
recorded read-only inputs, a small marker-owned live fixture, and removal of the
transaction engine/controller machinery.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Check every work-package failure class through a small test surface (Priority: P1)

A contributor changes work-package reading, layout, citation, source resolution or
rendering. They run one focused recorded work-package test case containing
explicit table rows and one small live contract case. The tests assert the real CLI
and library observable results, exact content/provenance, typed dispositions, exit
classes, failed read vs readable partial package, malformed/unsupported input,
entry-point parity and no-forbidden-write behavior. No test requires a new fake
project generator.

**Independent Test**: Inspect the failure-class mapping; for each baseline class
identify the surviving row/case and its exact assertion. Run the focused recorded
case without GitHub credentials and the maintained live contract suite with its
required authenticated `gh`/marked-fixture prerequisite (missing prerequisite is
an explicit failure, not a skip).

### User Story 2 — Run the native harness acceptance path end to end (Priority: P1)

A maintainer uses the packaged CLI acceptance path to read a selected issue and its
sources, produce and consume a work package, interrupt at a meaningful boundary,
recover, and inspect what is emitted. Scenarios vary issue shape, source
relationships, interruption and input changes. Independent assertions check
content/provenance and distinguish a failed read, a prematurely accepted package
and a forbidden write. Local installer, collision, watchdog, manifest/evidence and
static checks retain their distinct failure coverage through compact scenario
assertions.

**Independent Test**: Run the recorded/local harness scenarios. Run the focused
deterministic packaged-CLI variant function
`tests/test_harness_acceptance.py::test_packaged_cli_work_package_journey_variants`
through the focused recipe without external models; it produces/consumes,
interrupts/recover and independently checks content/provenance/forbidden-write
behavior across the issue-shape/source-relationship/interruption-boundary/
changed-input variants. Run the existing external native-model acceptance
separately as its explicit opt-in path.

### User Story 3 — Preserve real GitHub contracts and count removed fixture machinery (Priority: P2)

A reviewer checks that `tests/test_cross_repo_move.py` still proves the real
cross-repository sub-issue contract against the permanent anchors, #84's marker and
maintenance selection remain unchanged, and removed fixture machinery is measured.
The contribution records baseline-vs-final test function/case counts and
fixture-machinery line counts; no replacement fake-project manager or new fixture
workflow engine is introduced.

**Independent Test**: Inspect the count table, run focused preserved contract tests
where configured, and verify cross-repo test/anchors/marker code are unchanged.

### Edge Cases

- A baseline failure class with multiple matrix rows (invalid layout kinds,
  citation failure kinds, watchdogs, install collisions) maps to explicit table
  rows or subcases inside a surviving test function; no class may become a
  content-free loop or an assertion that only checks an internal flag.
- Live contract proofs are not replaced by captured mocks; recorded cases are not
  claimed to prove live pagination/relationship/publication or forbidden writes.
  The small live contract suite is required at the maintained acceptance boundary
  and fails explicitly when its prerequisite is missing; only external
  native-model harness acceptance is opt-in.
- Pure/recorded focused selections do not create a GitHub repository or unrelated
  fixture; the maintained live suite fails explicitly on missing auth/fixture and
  reports remote evidence rather than silently skipping.
- Removing fixture self-tests does not remove production behavior tests for
  mutation outcomes (`test_gh_transport.py`, `test_milestone*.py`).
- Cross-repository scratch anchors and #84 marker tests remain usable and are not
  archived or replaced.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `tests/test_work.py` and `tests/test_harness.py` combined MUST have
  at most five maintained test functions, at most six collected pytest cases and
  at most twelve named maintained end-to-end scenarios total (stricter than about
  10% of baseline 53 functions / 65 collected cases). Related failure classes MUST
  collapse into shared real-output assertions inside grouped scenarios; a loop or
  1:1 renamed table copying the removed baseline matrices is forbidden.
- **FR-002**: Every distinct failure class caught by the baseline matrices MUST map
  to a surviving assertion through the real affected CLI/library/boundary path.
  Include invalid/partial layouts, malformed JSON/shape/base64 responses, missing or
  unable issue/document reads, parent cycles, citation aliases/scope/URL delimiters,
  ref/tag/blob provenance and unsupported kinds, external responses/failures,
  rendering order/byte-offsets/dedup, entry-point parity, failed read vs readable
  partial vs exit status, harness-work prepare/next/finish chunk integrity,
  interruption/recovery, premature/modified/replayed streams, forbidden write/local
  state preservation, installer lifecycle/collision/unsafe link, watchdog timeout/
  reaping, provider comparison, manifest sealing and static type errors.
- **FR-003**: Read-only work-package cases MUST use authentic recorded input from
  the #86 fixture boundary (no GitHub repo/credentials; fail loudly on missing or
  unexpected capture); any live-required cases MUST use the small marker-owned
  isolated fixture. No new managed set of fake projects or replacement fixture
  scheduler is introduced.
- **FR-004**: The native harness acceptance path MUST be extended to exercise the
  packaged CLI: read a selected issue and its sources, produce and consume a work
  package, interrupt at a meaningful boundary, recover and inspect emitted output.
  It MUST explicitly vary issue shape, source relationships/citations, interruption
  boundary (for example prepare, between chunks, before finish) and changed inputs
  between read and recovery, with independent content/provenance assertions and
  distinctions among a failed read, a prematurely accepted package and a forbidden
  write. The existing `test_harness_acceptance.py` provides native-harness/install
  evidence but does not yet drive this packaged-CLI journey; that scenario must be
  added/extended, including a focused deterministic packaged-CLI variant function
  runnable through the focused recipe without external models alongside the
  existing opt-in external native-model acceptance. Changed input between read and
  recovery MUST use deterministic authentic captured states (for example two
  versioned recorded response snapshots before/after a real change, or an explicit
  sequenced recorded response captured from the real fixture), not a live-only or
  hand-written substitute; `tests/fixtures/work-package/recorded/**` and `replay.py`
  may supply that mechanism.
- **FR-005**: Real GitHub contract proof MUST remain: `tests/test_cross_repo_move.py`
  stays unchanged and real pagination/relationship/publication/uncertain-write
  observations remain live where recorded data cannot prove them; no mock may
  purport to prove the same contract. The live uncertain-write proof uses one owned
  real write whose client outcome is interrupted/timed out after dispatch,
  independent live GitHub readback of actual presence/absence (zero or one owned
  object), an indeterminate/uncertain classification assertion (never confirmed or
  rejected), and owned cleanup with verified absence, as specified by #86's
  boundary; production mutation outcome tests remain.
- **FR-006**: Fixture-building machinery removed with the reduction and #86 boundary
  MUST be counted (test files/functions/cases and fixture support lines) and
  recorded in delivery evidence; no transaction engine, controller namespace or
  replacement provisioning engine remains. #84's exact marker/filter/anchor behavior
  and maintenance selection remain unchanged.
- **FR-007**: The small live GitHub contract suite (real pagination with mid-page
  edit isolation/restoration, relationship, publication, read-only/no-forbidden-
  write, and the live uncertain-write proof with real write/interruption/readback/
  classification/owned cleanup) MUST run in the maintained acceptance boundary
  (CI/milestone) with an explicit prerequisite failure when authentication/fixture
  is unavailable; it MUST NOT silently skip or pass. Only the expensive external
  native-model harness acceptance may remain explicitly opt-in. Focused non-live
  selections run through the public focused recipe within the existing
  constitution's 60-second bound.
- **FR-008**: Delivery MUST include and verify the #86 boundary: the
  `tests/fixtures/work-package/setup.py` and `tests/conftest.py` transaction engine
  (mutation pacing/scheduler, concurrent comment jobs, phase operation ids,
  journal, uncertain-write discovery/partial-family reconstruction, recovery/resume)
  is gone, as is `test_harness.py`'s per-session fresh-repo fixture; read-only cases
  replay authentic captured responses (preserving original external URLs via
  mapping without rewriting input); one small marked long-lived isolated fixture
  (`{owner}/itree-work-package-fixture`) with verified default-branch commit/
  governing files and fixed base (including 101 ordered comments/known body+labels)
  is created/verified/reused via existing GitHub client and marker idempotent
  ownership (`fixture_repo_create_args`, `verify_fixture_marker`, `GithubApi`/`gh`)
  with no second provisioning engine. The shared fixture is **never routinely
  deleted**; per-run contracts create and clean only uniquely marked owned proof
  objects/changes through exact existing/small client methods with verified
  absence/terminal state (including serialized mid-page pagination body/label
  restoration); captures refresh only by explicit maintainer capture; failure
  retains the shared fixture and evidence. All existing distinct failure classes
  remain observable. Authoritative docs MUST describe final state and counts.

### Key Entities

- **Failure-class map**: ordered inventory pairing every baseline test function/
  case class with its surviving function/scenario and independent assertion.
- **Recorded work-package table row**: one authentic input/fixture case with
  expected exact content, provenance, disposition and exit outcome.
- **Live contract scenario**: small marked-fixture scenario for pagination,
  relationship, publication or read-only/uncertain-write proof.
- **Native harness acceptance scenario**: packaged CLI produce/consume/interrupt/
  recover observation with independent content/provenance/forbidden-write checks.
- **Count record**: before/after maintained functions, collected cases and fixture
  machinery lines.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Final `tests/test_work.py` + `tests/test_harness.py` count is ≤5 test
  functions, ≤6 collected cases and ≤12 named end-to-end scenarios (stricter than
  10% of baseline 53 functions / 65 cases); before/after counts and removed
  fixture-machinery lines are recorded.
- **SC-002**: A complete failure-class mapping demonstrates every baseline distinct
  failure class remains asserted through real behavior paths and grouped scenarios
  collapse multiple baseline functions into shared real-output assertions; each
  surviving scenario can fail for its named regression and none is a
  tautology/helper-only check or copied baseline matrix loop.
- **SC-003**: Read-only cases run without GitHub credentials/repo creation using
  authentic recorded input with original URLs preserved; the shared long-lived
  marked fixture is verified/reused (never routinely deleted, captures refreshed
  only explicitly) and live contract proofs use it; per-run uniquely marked owned
  proof objects/changes are created/cleaned via exact existing/small client methods
  with verified absence/terminal state (including serialized mid-page pagination
  body/label restore); failure retains shared fixture/evidence.
- **SC-004**: The native harness acceptance path proves packaged-CLI
  produce/consume/interrupt/recover across issue-shape, source-relationship,
  interruption-boundary and changed-input variants with independent
  content/provenance checks and distinguishes failed read, premature acceptance and
  forbidden write.
- **SC-005**: The small live GitHub contract suite executes in the maintained
  acceptance boundary (CI/milestone) and fails explicitly on missing prerequisite;
  only external native-model harness acceptance remains opt-in.
- **SC-006**: `test_cross_repo_move.py`, persistent anchors and #84 marker/filter
  behavior are unchanged; #86 transaction engine and any replacement fixture
  workflow/controller engine are absent; authoritative docs and counts reflect
  final state.

## Assumptions

- #86 lands the recorded fixture format, small live fixture ownership boundary and
  transaction-engine removal before #85's implementation units consume them; #86's
  acceptance does not depend on #85.
- Tests outside the named work-package/harness test surface retain their current
  scope unless directly required by removal of fixture machinery.
- The focused packaged-CLI acceptance variant function runs through the ordinary
  focused recipe without external models; the existing external native-model
  harness acceptance requires its explicit opt-in environment and available
  harness installations; unavailable live providers are reported as opt-in
  prerequisites, not as passing acceptance.
