# Data model: recorded and long-lived live fixture boundary

## Recorded fixture manifest

| Field | Meaning | Rule |
| --- | --- | --- |
| `schema_version` | Recorded fixture format version | Fixed; mismatch fails setup. |
| `source_revision` | itree revision used for capture/case | Baseline `aa08ea5...` or later recorded revision. |
| `captured_at` | UTC capture date/time | Provenance only. |
| `fixture_repo` / `fixture_refs` | Real repository/commit/refs captured from | Exact recorded identity; no fabricated repo. |
| `capture_command` | Command used to refresh captures | Explicit maintainer operation; not run by tests. |
| `requests` | Exact `gh`/HTTP request fingerprints | Missing or unexpected request fails; no live fallback. |
| `responses` | Exact `gh` stdout/stderr/exit and HTTP status/headers/body bytes | Verbatim authentic payloads; no success defaults. |
| `external_url_map` | Original external HTTPS/HTTP URL -> captured status/headers/body | Preserves authentic original URLs in fixture bodies/output; no URL rewriting; test-scoped HTTP(S) interception (stdlib proxy/test-CA trust if needed). |

## Long-lived live fixture record

| Field | Meaning | Rule |
| --- | --- | --- |
| `slug` | `{authenticated-owner}/itree-work-package-fixture` | Stable discoverable identity; verified before use. |
| `description_marker` | `GENERATED_FIXTURE_DESCRIPTION` | Verified by `verify_fixture_marker` exact identity/description; mismatch aborts before mutation. |
| `default_commit` | Initial `main` commit with minimal governing files (`AGENTS.md`, `INTENT.md`, `CONTRIBUTING.md`, `.specify/memory/constitution.md`, `src/itree/WORKFLOWS.md`, `docs/primary.md`, `docs/large.md` as needed) | Verified commit/tree/content; provides `defaultBranchRef.target.oid` for live work reads; no persistent local checkout (temporary `tmp_path` clone/copy for local-state hashing). |
| `base_issues` | Root/roadmap, selected managed, cited issue/comment, parent/child relation, fixed small/large/invalid harness issues | Fixed minimal content; verified, never regenerated on mismatch. |
| `pagination_issue` | Issue with 101 fixed ordered comments/bodies and known original body/labels | Crosses GitHub `comments(first:100)` boundary; order/IDs/body/labels verified live. |
| `creation` | Explicit create-only-if-absent sequence through marker/`gh`/`GithubApi` | Stops on first failure with remote state retained; no journal/pacing/resume/reconstruction. |
| `routine_cleanup` | Never deletes shared fixture | Only uniquely marked owned per-run proof objects are cleaned/restored with exact methods; verified absence/terminal state. |

## Owned proof objects and exact cleanup

| Object | Create/edit boundary | Cleanup/restore and verification |
| --- | --- | --- |
| Proof comment (publication freshness, harness freshness, slow-URL comment) | Existing `GithubApi.add_comment` | Small existing-client `GithubApi.delete_comment` REST `DELETE /repos/{owner}/{repo}/issues/comments/{comment_id}`; verify absent from `list_comments`/404. |
| Proof milestone (uncertain write) | Existing `GithubApi.create_planned_milestone` with unique marker title/effect | Small existing-client `GithubApi.delete_milestone` REST `DELETE /repos/{owner}/{repo}/milestones/{number}`; verify absent from `list_milestones`. |
| Mid-page pagination edit | Serialized live contract records original body/labels; `GithubApi.update_issue_body` + small `GithubApi.set_issue_labels` REST `PUT` | Minimal live-mutation serialization primitive in `live.py` (fcntl lock or enforced sequential non-xdist live execution; not controller barrier); restore exact original body/labels in `finally`; verify readback; base verification catches residue. |

## Uncertain-write observation

| Field | Meaning | Rule |
| --- | --- | --- |
| `operation` | `GithubApi.create_planned_milestone` with unique marker `MilestoneTitle` and `MilestoneEffect(kind=MilestoneEffectKind.create_milestone)` | Uses existing product `_run_mutation_command` indeterminate classification. |
| `interruption_hook` | Forwarding substitute `gh` on `PATH` sends real `POST repos/.../milestones`, then delays past 30s timeout or returns unusable/no-HTTP-status response | Deterministic uncertainty; `GithubIndeterminateError` raised; never confirmed/rejected. |
| `remote_state` | Independent `GithubApi.list_milestones()` readback by unique marker | Exactly zero or one matching owned milestone with expected title; no duplicate. |
| `cleanup` | `GithubApi.delete_milestone` if present + verified absent from live list | No journal/replay/reconstruction; failure leaves real evidence. |

## Harness fixture removal

`tests/test_harness.py` session fresh-repo fixture (lines 154-241) is deleted.
Non-live harness cases use recorded/local fixtures; live freshness/slow-URL cases
reuse fixed long-lived base issues with temporary proof comments via
`add_comment`/`delete_comment`. No new GitHub installation per session/run.

## Removed engine state (must not exist)

- mutation start timestamps / required start intervals / `pacing_seconds` and
  `FIXTURE-MUTATION`/`FIXTURE-STEP` timing records;
- `operation_id` registry/phase serial counters, `family-journal.jsonl`,
  `FamilyRecord`, `FamilyResult`, `_completed`, `_records`, `_remember`;
- `FixtureRecoveryError`, resume CLI, uncertain-write discovery/partial-family
  reconstruction/per-title/comment/tag/ref/attach recovery;
- concurrent comment job futures/stop events and controller namespace/worker
  readiness/timing verification state. The removed controller serial barrier is
  replaced only by the minimal live-mutation serialization primitive in `live.py`
  (fcntl lock or enforced sequential non-xdist live execution).
