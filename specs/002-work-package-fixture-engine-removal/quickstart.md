# Quickstart: recorded and long-lived work-package fixtures

## Run read-only recorded cases (no GitHub repository or credentials)

```sh
just test-file tests/test_work.py <recorded-case>
```

The selection extends the existing `GhBoundary` substitute-`gh` on `PATH` with
versioned authentic captured GitHub responses and an HTTP(S) URL-preserving interception boundary for
captured external responses. The real `itree work` CLI/library runs without
creating a repository; missing/unexpected requests fail with request identity.

## Refresh captures (explicit maintainer operation)

Capture from the real long-lived fixture and real external sources; record fixture
slug, git refs, source revision, capture timestamp and exact command in
`tests/fixtures/work-package/recorded/manifest.json` before committing payloads.
Never hand-edit response bodies to match expected output; never capture during a
normal test run.

## Live contracts with the long-lived marked fixture

Requires authenticated `gh`. The fixture is
`{authenticated-owner}/itree-work-package-fixture` (owner from `gh api user`),
marked with `GENERATED_FIXTURE_DESCRIPTION` and verified via exact identity/
description readback plus fixed base checks: initial `main` commit with minimal
governing files, fixed root/selected/cited/parented/small/large/invalid issues,
and pagination issue with 101 fixed ordered comments and known body/labels. It is
created only if absent through explicit marker/`gh`/`GithubApi` provisioning;
existing fixture is reused and never routinely deleted.

Live contracts create only small uniquely marked owned proof objects via exact
existing/small client methods (proof comments via `add_comment`/`delete_comment`
REST DELETE verified absent; proof milestones via
`create_planned_milestone`/`delete_milestone` REST DELETE verified absent), observe
real GitHub readback for:
- >100-comment pagination order and database IDs; mid-page body/label edit is
  serialized, original body/labels restored in `finally` and verified;
- native parent/child relationship;
- fresh-process publication visibility while original body stays identical;
- read-only/no-forbidden-write trace;
- interrupted/uncertain write: product `GithubApi.create_planned_milestone` with
  unique marker; forwarding substitute `gh` sends real write then delays past 30s
  timeout/no usable HTTP status so `GithubIndeterminateError` is raised; live
  `list_milestones` readback establishes actual presence (zero/one) or absence;
  `delete_milestone` cleanup if present and verified absence.

`test_harness.py` no longer creates/deletes a fresh repo per session; non-live
harness cases use recorded/local fixtures and live freshness/slow-URL use fixed
base issues with temporary proof comments (`add_comment`/`delete_comment`).

```sh
just test-file tests/test_work.py <live-contract-case>
```

Marker/identity/base mismatch aborts before mutation/cleanup. Failure leaves shared
fixture/evidence inspectable and reports actual remote state; no journal/resume/
reconstruction exists.

## Verify removal

Search fixture support for mutation pacing/scheduler, operation journal/ids,
concurrent comment jobs, uncertain-write discovery, partial-family reconstruction
and resume/recovery; none remain. Confirm `tests/test_cross_repo_move.py`, #84
marker/maintenance tests, production mutation tests and #85 requirements intact.
