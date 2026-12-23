# Research decisions for removing the work-package fixture transaction engine

## Baseline inspection at `aa08ea5a19c1f3ed403878f35b7e1f4553b4c2fd`

- `tests/fixtures/work-package/setup.py` (2,369 lines) implements a provisioning
  workflow beside the product: mutation pacing/timing (`MutationStart`,
  `RequestTiming`, `_begin_mutation`, `_is_mutation`, `_content_units`), concurrent
  comment families (`_run_comment_job`, `_comment_task`, `_comment_result`,
  `ThreadPoolExecutor`, `_stop_requested`), phase operation ids and journal
  (`_phase_operation_id`, `_journal_path`, `_records`, `_completed`, `_remember`,
  `FamilyRecord`, `FamilyResult`, `_record_family_response`), recovery/
  reconstruction/resume (`FixtureRecoveryError`, `resume`, `add_comment_phase`,
  `_matching_live_comment`, `_validate_completed_comment`, `add_ordered_comments`,
  `complete_fixture_objects`), and generated failover `gh` wrappers.
- `tests/conftest.py` (687 lines) adds controller namespace, xdist worker readiness,
  serial barriers, journal/timing checks, live object verification (15 issues, 119
  comments, 11 refs, 3 tags) and timing-bounded cleanup verification.
  `tests/test_work.py` is 1,406 lines / 33 functions / 41 collected cases;
  `tests/test_harness.py` is 1,516 lines / 20 functions / 24 cases.
  `tests/test_work_package_pacing.py` (28 lines), `tests/test_controller_namespace.py`
  (107 lines) and `tests/controller_probe/shared_execution.py` (18 lines) test only
  the removed machinery. `FixtureState` in `src/itree/models.py` has no production
  caller outside fixture support/tests.
- Existing precedents:
  - `tests/test_github_fixtures.py` splits captured JSON parser tests from real
    `TestLiveAdapterBoundary` proofs.
  - `tests/test_gh_transport.py::GhBoundary` already runs a real substitute `gh`
    executable on `PATH` with JSON scenarios/log, sanctioned by the #63 policy
    exception for a substitute-`gh` process contract; assertions are over itree's
    own argv/stdin/output and it does not fake GitHub success. The recorded
    boundary MUST reuse/extend this pattern rather than invent another reader.
  - `tests/test_cross_repo_move.py` and `tests/test_rails.py` use real `GithubApi`
    and scratch/anchor cleanup; `tests/test_maintenance_repos.py` uses
    `fixture_repo_create_args`, `verify_fixture_marker`, catalog readback and
    verified repository deletion (HTTP 404) for #84.
- External references verified: GitHub rate-limits documentation
  https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api
  says secondary limits can change without notice and may have undisclosed reasons;
  it does not promise transactional setup. `src/itree/WORKFLOWS.md:155` states
  GitHub has no cross-resource transaction for milestone operations.

## Decision: recorded read-only boundary

Reuse/extend `GhBoundary` (`tests/test_gh_transport.py`) as the substitute `gh`
executable on `PATH`, extended to serve versioned authentic captured responses keyed
by exact request fingerprint, plus an HTTP(S) URL-preserving interception boundary for captured external
HTTP responses. Recorded data captures exact `gh` argv/stdin/stdout/stderr/exit and
HTTP status/headers/body bytes from real fixture/external runs, with provenance
(fixture slug/refs, source revision, capture date/command). Missing or unexpected
requests fail loudly; no live fallback; no hand-written expected-success mocks.
Policy-exception record for `POLICY.NO_MOCK_PROOF`: owner #86 requests authentic
captured real responses/versioned fixtures; replacement invariant is verbatim
capture + fail-loud replay; boundary proof is the real itree CLI/library running
through its real parse/fetch/render/exit paths, with live contracts still live.

## Decision: long-lived marked live fixture

- Stable discoverable identity: `{authenticated-owner}/itree-work-package-fixture`
  (owner from `gh api user --jq .login`, fixed documented repository name). Exact
  identity and native description marker `GENERATED_FIXTURE_DESCRIPTION` are verified
  via `verify_fixture_marker` before every use; mismatch aborts before mutation or
  cleanup.
- Creation only if absent through an explicit one-time helper using
  `fixture_repo_create_args` + `verify_fixture_marker` + existing `gh`/`GithubApi`
  operations. The helper creates the minimal fixed base sequentially and stops on
  first failure, leaving actual remote state inspectable; no journal, pacing gate,
  operation-id registry, parallel comment family, resume or reconstruction.
- Fixed minimal base data: one initial `main` commit with minimal governing files
  (`AGENTS.md`, `INTENT.md`, `CONTRIBUTING.md`, `.specify/memory/constitution.md`,
  `src/itree/WORKFLOWS.md`, `docs/primary.md`, `docs/large.md` as needed) so
  `defaultBranchRef.target.oid` and live work reads work; root/roadmap issue,
  selected managed issue with stable sections, cited issue/comment, one parent/
  child relationship, fixed small managed/large legacy/invalid issues for live
  harness cases, and one pagination issue with **101 fixed ordered comments**
  crossing GitHub's `comments(first:100)` boundary with known original body and
  labels. No persistent local checkout; local-state hash cases use temporary
  `tmp_path` clone/copy from the verified base commit. Base verification checks
  commit/governing files/issues/comments/order/body/labels; mismatch fails instead
  of regenerating.
- Reuse: routine live contracts never delete the shared fixture. Each contract
  creates only small uniquely marked owned proof objects through exact named
  existing/small existing-client methods following `GithubApi._exec`: proof
  comments via `add_comment`/REST `delete_comment`, verify absent in
  `list_comments`/404; proof milestones via `create_planned_milestone`/REST
  `GithubApi.delete_milestone`, verify absent in `list_milestones`. Mid-page
  pagination body/label edit runs under one minimal live-mutation serialization
  primitive in `live.py` (fcntl lock or enforced sequential non-xdist live
  execution): record original body/labels, edit via `update_issue_body` and small
  `set_issue_labels` REST PUT, assert behavior, restore exact originals in
  `finally` and verify readback; base verification catches residue.
- Harness: remove `test_harness.py` session fixture that creates/deletes a fresh
  marked repo per run (lines 154-241). Non-live harness cases use recorded/local
  fixtures; live harness freshness/slow-URL cases reuse fixed base issues with
  temporary proof comments via `add_comment`/`delete_comment` and verified absence.
- External recorded URL mapping preserves authentic original URLs in fixture bodies;
  no URL rewriting. A test-scoped local HTTP(S) interception boundary maps original
  URL to captured status/headers/body (stdlib proxy/test-CA trust in test env if
  HTTPS needed) so requested/canonical/alias/final provenance assertions unchanged.
- Refresh: explicit maintainer capture command refreshes `recorded/` from the real
  long-lived fixture/external sources and records provenance; not a test-run action.

## Decision: interrupted/uncertain write live proof

Real write, uncertain outcome, actual readback:

1. Product operation: `GithubApi.create_planned_milestone(MilestoneTitle(unique-
   marker), MilestoneEffect(kind=MilestoneEffectKind.create_milestone))`
   on the long-lived marked fixture. It uses existing `_run_mutation_command`
   timeout/indeterminate classification.
2. Deterministic interruption hook: a real substitute `gh` wrapper on `PATH`
   (extending `GhBoundary`) forwards the real `gh api --include -X POST
   repos/.../milestones` request to GitHub, then delays its response beyond the
   client's 30-second timeout (or emits an unusable/no-HTTP-status response), so
   the product raises `GithubIndeterminateError`.
3. Independent live readback: `GithubApi.list_milestones()` by unique marker
   observes actual remote presence (exactly one matching milestone with expected
   title) or absence. Assert indeterminate/uncertain classification (never
   confirmed or rejected) matches actual remote state.
4. Cleanup: if present, delete only that owned milestone via small existing-client
   `GithubApi.delete_milestone(number)` (REST DELETE
   `/repos/{owner}/{repo}/milestones/{number}`, following `_exec` pattern) and
   verify absence from `list_milestones`; if absent, assert no delete needed.
5. No journal/scheduler/replay/reconstruction. Existing production uncertainty
   tests (`test_gh_transport.py`, `test_milestone*.py`) remain unchanged.

## Complete failure-class classification (recorded vs live)

| Existing class group | Boundary |
| --- | --- |
| Managed/legacy/fenced layout, section index/order, line/byte offsets, renderer order, entry-point parity, selected/ancestor once/provenance, local decoy preservation, governing docs default branch | Recorded authentic response + real CLI/library entry points |
| Invalid layouts (duplicate, nested, unknown, partial, reordered, unterminated), parent cycle readable content exit 2, unreadable selected issue exit 3, required comment-read failure exit 3, internal invariant exit 1, malformed selected/page JSON, malformed governing shape/base64, malformed citation transport/parse, incomplete external body | Recorded authentic payloads/failure responses + real CLI/library exit/package assertions |
| Citation canonicalization/aliases, empty query/fragment delimiters, one-hop scope, nested links not recursed, ref/tag/blob provenance (pinned/branch/slash/annotated/ambiguous/missing/non-commit/directory/submodule/pull/large blob), external exact text/media, unsupported/failed source typed dispositions, absent governing doc | Recorded authentic GitHub/external responses + real CLI/library |
| Real >100-comment pagination order/DB IDs, native parent/child relationship, fresh-process publication visibility with original body unchanged, read-only/no-forbidden-write trace | **Live** long-lived marked fixture + owned per-run proof objects; real GitHub readback/trace |
| Interrupted/uncertain writes requiring actual remote evidence | **Live uncertain-write proof** described above; existing production uncertainty tests retained |
| Harness work-read/freshness/chunks/errors/prepare/deadline/manifest/stream/install/watchdog/evidence/static classes | Recorded responses where read-only; local tmp/evidence fixtures for installer/watchdog/evidence; live freshness shared with live contract where required |

## Decisions on removal

- Delete mutation pacing/scheduler, journal, operation ids, operation-family
  reconstruction, resume/recovery, concurrent comment job orchestration and
  generated-resource recovery state.
- Delete `tests/test_work_package_pacing.py`,
  `tests/test_controller_namespace.py`, `tests/controller_probe/shared_execution.py`
  and controller/journal hooks in `tests/conftest.py`.
- Remove `FixtureState` from `src/itree/models.py` if no production caller remains.
- `tests/fixtures/work-package/README.md` and `README.md` to document the
  delivered recorded/long-lived fixture boundary, stable identity, base commit/
  governing files/101-comment body+labels, owned cleanup methods, mid-page restore,
  harness per-session fixture removal, external URL-preserving replay and capture
  refresh.

## Resolved questions

- *Where do captures live?* `tests/fixtures/work-package/recorded/` with manifest
  provenance; raw transient logs stay outside Git.
- *Does this change product behavior?* No, beyond a small existing-client cleanup
  helper if required; production tests remain.
- *Does #86 wait for #85?* No; #86 removes engine/separates evidence even if test
  count unchanged; #85 consumes this boundary for count reduction.
