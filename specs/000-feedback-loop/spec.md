# Feature Specification: Feedback loop of work on itree

**Feature Branch**: `000-feedback-loop`
**Created**: 2026-12-16
**Status**: Draft
**Input**: The shared constitution defaults in [dzackgarza/ai `spec-kit/workflows/README.md`](https://github.com/dzackgarza/ai/blob/main/spec-kit/workflows/README.md) require one specification per Spec Kit setup for the feedback loop of work on the repository: what the focused loop runs, its process bound, how each run records its timing, and the triage of a loop that gets slow. This repository's constitution ("Tests and measurements") states the obligations: a focused process bounded to 60 seconds, explicit dependency preparation, a Tier 1 milestone run under five minutes, diagnostic logs and elapsed times kept with setup, fixtures, revision, environment and input size, and a timing-triage record. The README ("Development") names the commands. This specification records what exists at the measured revision and which obligations each command meets.

## Current state (measured at aa08ea5)

| Command | What it runs | Bound |
|---|---|---|
| `just test-prepare` (private) | `uv sync --frozen --group test` | none; run explicitly, never by a test command |
| `just test-file <file> [case]` | shared `ai-test-focus --runner pytest`: one pytest file or node, full log and JUnit report under `<git-common-dir>/ai-review-ci/test-focus/` | 60 s process bound; no overlapping runs in one repository |
| `just test-commit` (pre-commit) | `ai-review-ci local-check --scope staged`: syntax checks of staged files, no behavioral tests | shared QC |
| `just test-push` (pre-push) | `ai-review-ci local-check --scope push`: syntax checks of outgoing commits, no behavioral tests | shared QC |
| `just test-ci` (private) | shared `python.just test-ci`: the whole pytest suite under coverage plus syntax, type, lint, format, dependency, AST, import, duplication and slop checks | none stated |
| CI (`.github/workflows/development.yml`) | shared `_qc.yml`, `tier: test-ci`, `enforcement: correctness`, on every push; uploads `.ai-review-ci/python/pytest-history/*.jsonl` as an artifact | GitHub job limits |

Measured in a cloud container without credentials that can create repositories under the account (`uv run --frozen --group test python -m pytest -q -k "not live"`): 28 test files, 451 collected cases, 19 deselected by `not live`, 432 run; 352 passed, 20 failed and 60 errored in 62.27 s. All 80 failures and errors are the work-package and harness fixtures failing at `gh repo create dzackgarza/itree-work-package-…`. Nine files under `tests/` (`conftest.py`, `test_build_dag.py`, `test_cli.py`, `test_github_fixtures.py`, `test_maintenance_repos.py`, `test_rails.py`, `test_scan.py`, `test_work.py`, `test_work_package_pacing.py`) reference the generated GitHub fixture. The last 60 push runs of Development diagnostics on GitHub all ended in failure; the run at aa08ea5 recorded 16 checks with 7 failures in 2 min 35 s. Which checks failed is in the run's `.qc-triage` record, which this measurement could not read.

## User Scenarios & Testing

### User Story 1 - Check one case in seconds (Priority: P1)

An agent changing one behavior selects the case or small file that proves it and gets a verdict inside the bound, with the full failure output kept.

**Acceptance Scenarios**:

1. **Given** a change to a pure parser, model or rendering function, **When** the agent runs `just test-file tests/<file>.py <case>`, **Then** the process ends inside 60 seconds or is killed at it, creates no GitHub repository, and prints the retained log and JUnit paths. *Current state: met; the README states that pure cases and deselected live cases create no repository.*
2. **Given** a selected case whose fixture closure requires the live work-package fixture, **When** the agent runs it focused, **Then** fixture creation and cleanup count inside the same bound. *Current state: unmeasured; the fixture is created per run through `tests/fixtures/work-package/setup.py` (see [#86](https://github.com/dzackgarza/itree/issues/86)).*

### User Story 2 - Hooks stay cheap; Tier 1 qualifies a milestone (Priority: P1)

**Acceptance Scenarios**:

1. **Given** a commit or push, **When** the hooks run, **Then** they run syntax checks only and never install dependencies, build, or run behavioral tests. *Current state: met.*
2. **Given** a milestone, **When** the agent runs the Tier 1 selection, **Then** it covers the common workflow and the branches that change its result and completes in under five minutes. *Current state: not met; no command names the Tier 1 selection (FR-003).*
3. **Given** a push, **When** CI runs `test-ci`, **Then** the correctness checks pass or the failure is triaged against the change. *Current state: not met; every recent push run failed (FR-005).*

### User Story 3 - A slow loop gets triaged from records (Priority: P2)

**Acceptance Scenarios**:

1. **Given** a run that exceeds its bound or grows slower, **When** the agent triages it, **Then** the elapsed times of earlier runs at known revisions, environments and input sizes are available, and the triage records cost per call, call count, total cost, priority, proposed change and measured cost after the change. *Current state: partly met (FR-004).*

## Requirements

- **FR-001**: The focused command MUST run one pytest file or node through `ai-test-focus` under a 60-second process bound and MUST NOT install dependencies. *Current state: met (`just test-file`).*
- **FR-002**: Dependencies MUST be prepared by `just test-prepare` and never by a test command or hook. *Current state: met.*
- **FR-003**: A public command MUST name the Tier 1 selection the constitution defines, and its complete run MUST finish in under five minutes. *Current state: not met. No recipe or marker names Tier 1, and 80 of the 432 cases outside the `live` selection depend on a generated GitHub repository whose provisioning machinery [#86](https://github.com/dzackgarza/itree/issues/86) (and the test-count reduction in [#85](https://github.com/dzackgarza/itree/issues/85)) replaces with recorded input plus a small long-lived live fixture. The Tier 1 selection follows from that split; this specification adds no selection of its own.*
- **FR-004**: Every focused, Tier 1 and CI run MUST keep its log and elapsed time with revision, environment and input size, in a location named by this specification. *Current state: partly met. Focused runs keep their log and JUnit report under the git common directory; CI uploads pytest history as a workflow artifact; neither location is in the repository. The shared defaults put timing history in the repository while ai-review-ci keeps it outside Git: [dzackgarza/ai#84](https://github.com/dzackgarza/ai/issues/84).*
- **FR-005**: CI MUST run `test-ci` on every push with `enforcement: correctness`, and a failing correctness check MUST be triaged on the revision that introduced it. *Current state: CI runs on every push; all of the last 60 runs failed (7 of 16 checks at aa08ea5).*
- **FR-006**: GitHub operations performed by tests MUST be recorded with their outcomes and MUST NOT expose credentials. *Current state: the fixture logs each `gh` command with elapsed seconds and exit status (`FIXTURE-STEP` lines).*

## Success Criteria

- **SC-001**: A focused pure case returns a verdict in under 60 seconds without network access to repository creation.
- **SC-002**: The named Tier 1 command completes in under five minutes on a clean checkout with prepared dependencies.
- **SC-003**: Development diagnostics passes its correctness checks on the default branch.
- **SC-004**: The elapsed times of the last runs of each tier can be read for a given revision.

## Assumptions

- The constitution's Tier 1 definition and the fixture split in [#85](https://github.com/dzackgarza/itree/issues/85) and [#86](https://github.com/dzackgarza/itree/issues/86) are the authority for the selection; this specification records the obligation and its current state.
- Measurements were taken in a container whose GitHub credential cannot create repositories under the account, so the 80 fixture failures reflect that environment; the CI failures are a separate observation.
