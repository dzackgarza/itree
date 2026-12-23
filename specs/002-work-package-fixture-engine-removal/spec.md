# Feature Specification: Remove the work-package fixture transaction engine

**Feature Branch**: `002-work-package-fixture-engine-removal`
**Created**: 2026-12-15
**Status**: Draft (revised after design review 1)
**Input**: Owning work unit [dzackgarza/itree#86](https://github.com/dzackgarza/itree/issues/86) and the revised accepted-design candidate in private run `b8d7e174`.
**Baseline revision**: `aa08ea5a19c1f3ed403878f35b7e1f4553b4c2fd`

This feature advances NS-003: a reviewer can trace each required behavior to real
observable evidence while the test suite stops maintaining a second workflow
engine for its own setup. It does not weaken #84's fixture exclusion, #85's test
count goal, or `test_cross_repo_move.py`'s live GitHub contract.

## Current state (measured at `aa08ea5`)

`tests/fixtures/work-package/setup.py` is 2,369 lines. It provisions a fresh
GitHub repository per run (15 issues, 1 PR, 119 comments, 11 refs, 3 tags) and
contains a provisioning workflow engine: mutation timing/content-object pacing
(`_begin_mutation`, `_content_units`, `MutationStart`, `RequestTiming`), concurrent
comment jobs (`_run_comment_job`, `_comment_task`, `_comment_result`), stable phase
operation ids (`_phase_operation_id`), a local progress journal (`_journal_path`,
`_records`, `_completed`, `_remember`, `FamilyRecord`), read-back/discovery/
reconstruction of partially created remote families (`resume`, `add_comment_phase`,
`complete_fixture_objects`, per-family checks), and generated failover `gh`
wrappers. `tests/conftest.py` is 687 lines and adds a controller namespace, worker
readiness barriers, serialized execution, journal/timing checks, live-object
verification, and timing-bounded cleanup. `tests/test_harness.py` also has a
session fixture (lines 154-241) that creates/deletes a fresh marked repository per
run and mutates it for live freshness. `tests/test_work.py` is 1,406 lines
(33 functions/41 collected cases), `tests/test_harness.py` is 1,516 lines
(20 functions/24 cases); `tests/test_work_package_pacing.py`,
`tests/test_controller_namespace.py` and `tests/controller_probe/shared_execution.py`
exercise the removed machinery directly. `FixtureState` in `src/itree/models.py` is
used only by this fixture machinery.

Existing precedents: `tests/test_github_fixtures.py` separates captured JSON parser
tests from live `TestLiveAdapterBoundary` proofs;
`tests/test_gh_transport.py::GhBoundary` runs a real substitute `gh` executable on
`PATH` with JSON scenarios/log under the #63 exception; `tests/test_maintenance_repos.py`
creates marked disposable repositories with `fixture_repo_create_args`, verifies
exact identity/description via `verify_fixture_marker`, and deletes/verifies
absence; `tests/test_cross_repo_move.py` uses the permanent anchors. The recorded
read-only boundary MUST reuse/extend the existing `GhBoundary` substitute-`gh`
pattern rather than introduce a new generic reader, plus an HTTP(S) URL-preserving
interception boundary (stdlib proxy/test-CA as needed) for captured external
responses. Policy-exception record for
`POLICY.NO_MOCK_PROOF`: #86 explicitly requests authentic captured real responses
as versioned fixtures for read-only cases; replacement invariant: responses are
captured verbatim from a real fixture/external run with provenance and replay fails
on any missing/unexpected request; boundary proof: real itree CLI/library code
parses/fetches/renders/exits and live GitHub contracts remain live.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Prove read-only work-package behavior from authentic recorded input (Priority: P1)

A maintainer runs work-package parser, layout, source-provenance, citation and
rendering cases without creating a GitHub repository or needing GitHub credentials.
The recorded boundary extends the existing `GhBoundary` substitute-`gh` on `PATH`
and an HTTP(S) URL-preserving interception boundary (stdlib proxy/test-CA as
needed) to replay versioned responses captured verbatim from the real fixture and
real external sources without rewriting fixture-body URLs. The real `itree work` CLI/library
path produces exact content, provenance, typed dispositions, failure classification
and exit codes. A missing or unexpected request fails loudly with its request
fingerprint instead of live fallback or fabricated success.

**Independent Test**: Run the recorded work-package scenario without GitHub
credentials and the maintained live contract scenario with its required
authenticated `gh`/marked-fixture prerequisite (missing prerequisite fails
explicitly). No scripted test creates a new fixture repository each run; every
mapped read-only failure class produces its exact observable output and every live
contract observes real GitHub readback/owned cleanup.

### User Story 2 — Reuse one small long-lived marked live fixture for real GitHub contracts (Priority: P1)

A maintainer runs live contracts requiring real GitHub behavior: real comment
pagination order/IDs, native parent/child relationships, publication freshness,
read-only/no-forbidden-write trace, and interrupted/uncertain write evidence where
actual remote state is required. The fixture is **one long-lived marked repository**
with stable discoverable identity `{authenticated-owner}/itree-work-package-fixture`,
created **only if absent** through existing marker helpers (`fixture_repo_create_args`
+ `verify_fixture_marker`) and the existing `GithubApi`/`gh` client boundary. It
persists minimal fixed base data: one initial `main` commit with minimal governing
files (`AGENTS.md`, `INTENT.md`, `CONTRIBUTING.md`,
`.specify/memory/constitution.md`, `src/itree/WORKFLOWS.md`, `docs/primary.md`,
`docs/large.md` as needed); root/roadmap issue, selected managed issue, cited
issue/comment, one parented child relationship, fixed small managed/large legacy/
invalid issues for live harness cases, and one pagination issue with **101 fixed
ordered comments** crossing GitHub's `comments(first:100)` boundary with known
original body and labels. No persistent local fixture checkout is maintained; any
local checkout for local-state hashing is a temporary `tmp_path` clone/copy from
the verified base commit. Before every use the exact identity, marker, default
branch commit/governing files, fixed base data and original pagination body/labels
are verified. The shared fixture is **never deleted by routine tests**. Per-run
live contracts create only small uniquely marked owned proof objects through
existing/small existing-client operations, verify real GitHub readback, and clean
only those owned objects with exact named cleanup: proof comments through REST
`DELETE /repos/{owner}/{repo}/issues/comments/{comment_id}` via
`GithubApi.delete_comment`, verified absent from `list_comments`/404; proof
milestones through REST `DELETE /repos/{owner}/{repo}/milestones/{number}` via
`GithubApi.delete_milestone`, verified absent from `list_milestones`. Mid-page
pagination body/label edits run under one minimal live-mutation serialization
primitive in `live.py` (fcntl lock or enforced sequential non-xdist live
execution): record original body/labels, edit via `update_issue_body` and a small
`set_issue_labels` REST PUT method, assert mid-page behavior, restore exact
original body/labels in `finally` and verify readback; base verification catches
residue. A failure leaves the shared fixture and remote evidence inspectable and
reports actual remote state; there is no journal, scheduler or automatic recovery.
An explicit maintainer capture refresh from this real fixture and real external
sources updates versioned recorded responses with provenance (slug, refs, revision,
date, command). `test_harness.py`'s per-session fresh repository fixture is
removed: non-live harness cases use recorded/local fixtures; live freshness/slow-
URL cases reuse the long-lived fixed issues with temporary proof comments
created/cleaned via `add_comment`/`delete_comment`.

**Independent Test**: With authenticated `gh` and the marked long-lived fixture,
run the live contract scenario repeatedly: the same marked fixture is
verified/reused, not recreated/deleted; real pagination/relationship/publication/
read-only behavior is observed; only owned per-run proof objects are created/
cleaned and absence verified; marker/identity/base mismatch aborts before
mutation. The maintained acceptance boundary fails explicitly if this prerequisite
is unavailable rather than skipping.

### User Story 3 — Prove interrupted/uncertain writes at the real remote boundary (Priority: P1)

A live uncertain-write scenario performs one real intentional write through the
existing client boundary: product operation
`GithubApi.create_planned_milestone(MilestoneTitle(unique-marker),
MilestoneEffect(kind=MilestoneEffectKind.create_milestone))`. A deterministic forwarding
substitute-`gh` wrapper on `PATH` sends the real `gh api --include -X POST
repos/.../milestones` request to GitHub and then delays its response beyond
`_run_mutation_command`'s 30-second timeout (or returns an unusable/no-HTTP-status
response), causing the product to raise `GithubIndeterminateError`. An independent
live `GithubApi.list_milestones()` read back by unique marker observes actual
remote presence (exactly one matching milestone) or absence. The scenario asserts
indeterminate/uncertain classification, never confirmed or rejected, and matches
actual remote state; it then deletes only that owned milestone via
`GithubApi.delete_milestone` (REST DELETE) if present and verifies absence from
`list_milestones`. Existing production mutation-outcome tests remain. No journal,
operation-id registry, pacing scheduler or reconstruction is used.

**Independent Test**: Run the live uncertain-write scenario with real `gh`/GitHub;
assert actual readback state, uncertain classification, and verified owned cleanup;
inspect source for absence of fixture recovery/journal machinery.

### User Story 4 — Remove the transaction engine without replacing it (Priority: P2)

A reviewer inspects fixture support at the delivered revision. No mutation pacing/
scheduler, concurrent comment job orchestration, phase operation ids, journal,
uncertain-write discovery, partial-family reconstruction, resume/recovery, or
replacement generic provisioning workflow remains. Fixture-specific state model is
removed or test-local as appropriate. All existing distinct failure classes are
mapped to a recorded case or a live contract/live uncertain-write proof; captured
cases do not substitute for live contract proofs.

**Independent Test**: Source search finds none of the removed responsibilities and
no replacement engine; recorded/live selections and existing production tests pass.

### Edge Cases

- Unrecorded `gh` request or missing recorded external response fails with request
  identity; never falls back to live network or fabricated success.
- Captured responses are real payload shapes/bytes with provenance; they are not
  hand-written expected-success mocks.
- Live fixture base/data/identity/marker/original-body-labels mismatch aborts
  before mutation; routine cleanup deletes only uniquely owned proof objects
  through exact named client endpoints/methods, never the shared fixture, and
  verifies absence/terminal state where applicable.
- Mid-page pagination edits are serialized and restored/verified in `finally`;
  base verification catches residue. Temporary proof comments/milestones for
  publication/uncertain-write/slow-url are cleaned with verified absence.
- Recorded external URL mapping preserves authentic original URLs and
  canonical/alias/final provenance; it does not rewrite fixture-body URLs. HTTPS
  external captures use a test-scoped HTTP(S) interception boundary (for example
  stdlib proxy plus test-CA trust in test environment) keyed by original URL.
- `test_harness.py` no longer creates/deletes a fresh marked repo per session; live
  harness freshness/slow-URL use fixed base issues plus temporary proof comments
  and exact cleanup.
- Failed live base creation or write stops with real remote state retained for
  inspection; no journal replay/resume/partial-family reconstruction.
- Production uncertain/rejected write classification remains; real uncertain write
  uses actual remote readback rather than presupposing success.
- Permanent scratch anchors `dzackgarza/itree-e2e-scratch`,
  `dzackgarza/itree-e2e-scratch-foreign` and `tests/test_cross_repo_move.py` remain
  unchanged; #84 marker/maintenance filter remains unchanged.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Delete the bespoke remote fixture transaction engine from fixture
  support, including mutation timing/pacing/scheduler, concurrent comment jobs,
  stable phase operation ids, operation journal, uncertain-write discovery, partial
  family reconstruction, resume, and generated-resource recovery state. Never wrap
  or replace it with another provisioning workflow engine.
- **FR-002**: Read-only parser, layout, source-provenance, citation, rendering and
  typed read-failure cases MUST use authentic versioned recorded input captured
  verbatim from real GitHub/external responses. The recorded boundary MUST
  reuse/extend the existing `GhBoundary` substitute-`gh` on `PATH` pattern plus an
  HTTP(S) URL-preserving interception boundary (stdlib proxy/test-CA as needed, no
  fixture-body URL rewriting), record provenance (fixture slug/refs, source revision,
  date, command), fail loudly on missing/unexpected requests, create no GitHub
  repository, and retain exact observable assertions.
- **FR-003**: Live GitHub contracts MUST use one small long-lived isolated marked
  fixture `{owner}/itree-work-package-fixture` created only if absent via
  `fixture_repo_create_args` + `verify_fixture_marker` and existing `GithubApi`/`gh`
  client ownership; it MUST persist fixed minimal base data: an initial `main`
  commit with minimal governing files, root/selected/cited/parented issues, fixed
  small/large/invalid harness issues, and one pagination issue with >100 fixed
  ordered comments and known original body/labels. It is verified/reused without
  routine deletion. Mid-page body/label edits are serialized and restored/verified;
  per-run uniquely marked proof objects are created/cleaned through exact named
  existing/small existing-client methods (REST DELETE comment via
  `GithubApi.delete_comment`; REST DELETE milestone via
  `GithubApi.delete_milestone`, with verified absence from live lists; one minimal
  live-mutation serialization primitive in `live.py` (fcntl lock or enforced
  sequential non-xdist live execution) guards temporary mid-page body/label edits;
  `test_harness.py`'s per-session fresh repo fixture is removed; non-live harness
  cases use recorded/local fixtures. Failure leaves shared fixture/evidence
  inspectable; no second provisioning scheduler/journal exists.
- **FR-004**: Existing distinct failure classes MUST remain observable. Captured
  read-only cases MUST NOT substitute for live proofs: real pagination order/IDs
  and mid-page edit isolation, native relationships, publication freshness (fresh
  process sees new comment while original body stays identical) and read-only/
  forbidden-write trace stay live. Interrupted/uncertain writes requiring actual
  remote evidence MUST be proven by product operation
  `GithubApi.create_planned_milestone` with unique marker and a deterministic
  forwarding substitute-`gh` hook that sends the real write to GitHub then delays/
  returns no usable HTTP status past timeout, causing `GithubIndeterminateError`;
  independent live `list_milestones` readback establishes actual presence/absence,
  indeterminate classification (not confirmed/rejected) is asserted, and owned
  milestone cleanup via `delete_milestone` verifies absence. Existing production
  uncertainty tests remain.
- **FR-005**: Remaining fixture provisioning MUST use existing `itree.github`
  helpers/client (`fixture_repo_create_args`, `verify_fixture_marker`, `GithubApi`,
  `gh`) and supported marker/idempotent ownership boundary; small existing-client
  methods needed for owned proof cleanup/edit (`delete_comment`, `delete_milestone`,
  `set_issue_labels`) follow `GithubApi._exec` patterns; no generic second
  provisioning scheduler/journal/operation registry/recovery engine is permitted.
- **FR-006**: `tests/test_cross_repo_move.py`, permanent scratch anchors, and #84's
  exact marker/exclusion behavior (`fixture_repo_create_args`,
  `verify_fixture_marker`, `maintenance_candidates`, `maintenance-repos`,
  `scan --maintenance`) MUST remain intact. #85's distinct test-count target remains
  owned by #85 and is not weakened.
- **FR-007**: Fixture-engine-only tests and controller probe
  (`tests/test_work_package_pacing.py`, `tests/test_controller_namespace.py`,
  `tests/controller_probe/shared_execution.py`, journal/controller hooks in
  `tests/conftest.py`) MUST be removed with the machinery they test. Authoritative
  docs (`README.md`, `tests/fixtures/work-package/README.md`) MUST describe the
  delivered recorded/long-lived-live architecture and contain no obsolete engine/
  resume/controller instructions.

### Key Entities

- **Recorded fixture**: versioned authentic captured GitHub/external responses with
  provenance replayed through existing substitute-`gh`/HTTP(S) URL-preserving interception boundary;
  original external URLs preserved via capture map; missing/unexpected requests fail.
- **Long-lived marked live fixture**: stable
  `{owner}/itree-work-package-fixture` repository with #84 native description
  marker, verified identity/default main commit/minimal governing files/fixed base
  data/101-comment pagination issue body+labels; never routinely deleted.
- **Owned proof object/change**: per-run uniquely marked comment/milestone or
  serialized restored body/label edit created and cleaned/restored only through
  exact named existing/small client methods with verified absence; minimal
  live-mutation serialization primitive in `live.py` guards temporary edits.
- **Uncertain-write live proof**: real `create_planned_milestone` write with
  forwarding substitute-`gh` delay/no-status timeout hook causing
  `GithubIndeterminateError`, live `list_milestones` readback of zero/one owned
  milestone, `delete_milestone` cleanup verified absent.
- **Supported ownership boundary**: existing marker helpers plus existing/small
  GitHub client/`gh` operations; no scheduler/journal state.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Source inspection finds zero mutation scheduler/pacing, operation
  journal/id, concurrent comment job, recovery/resume or partial-family
  reconstruction code and no replacement provisioning engine.
- **SC-002**: Recorded work-package cases pass without GitHub credentials/repository
  creation, fail on an uncaptured request, and reproduce baseline exact content/
  provenance/dispositions/exit classes for all mapped read-only classes.
- **SC-003**: Live contract case reuses the same verified marked long-lived fixture
  without recreating/deleting it; verifies default main commit/minimal governing
  files/fixed base/101-comment pagination original body+labels; observes real
  pagination order/IDs and mid-page edit restored/verified, relationships,
  publication freshness and read-only/no-forbidden-write behavior; creates/cleans/
  restores only uniquely marked owned proof comments/milestones/changes through
  exact named existing/small client methods with verified absence/terminal state;
  no per-session harness fresh repo remains; marker/identity/base mismatch refuses
  mutation/cleanup.
- **SC-004**: Live uncertain-write scenario uses `GithubApi.create_planned_milestone`
  with a forwarding substitute-`gh` delay/no-status interruption hook raising
  `GithubIndeterminateError`, observes actual GitHub remote state via independent
  live `list_milestones` readback (zero or one owned milestone), asserts
  indeterminate classification (not confirmed/rejected), and cleans/verifies
  absence via `delete_milestone`.
- **SC-005**: Complete failure-class mapping shows every existing distinct class
  remains asserted by either an authentic recorded case or a live contract/live
  uncertain-write proof; captured cases never claim to prove live contracts.
- **SC-006**: `tests/test_cross_repo_move.py`, #84 marker/filter/anchors and #85's
  requirements remain valid; production mutation tests remain; authoritative docs
  match delivered architecture.

## Assumptions

- Authenticated `gh` and the long-lived marked fixture are available for explicit
  live contract runs; read-only recorded cases need neither.
- Captured responses are refreshed only by an explicit maintainer capture from the
  real fixture/external sources and checked in with provenance.
- Production `itree` behavior outside tests is unchanged except any small existing
  client method needed for owned proof cleanup, which follows existing client
  patterns.
