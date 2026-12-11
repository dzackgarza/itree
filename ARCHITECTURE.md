# itree: source architecture

Inspected commit: [`97b947ba25e895f2820328338c55240122f9ac25`](https://github.com/dzackgarza/itree/tree/97b947ba25e895f2820328338c55240122f9ac25). Inspection date: **2026-12-11**.

The code implements an invocation-driven GitHub issue-tree CLI/library and an agent work-package transport. GitHub holds authoritative issue state. Local code owns graph transformation/readiness, guarded structural operations, contract diagnostics, exact content assembly, Spec Kit installation adapters and chunk/evidence integrity. It does not implement an autonomous issue worker or model inference engine.

This document describes the checked-in implementation and configuration. The canonical model is [model.c4](docs/architecture/model.c4); [rendered views](docs/architecture/README.md), [native JSON](docs/architecture/model.json), and the [tracked source census](docs/architecture/source-files.csv) accompany it.

## Entrypoints and implemented scope

The installed `itree` script and module entrypoint dispatch Cyclopts commands. Structural operations, graph queries/next/triage, doctor/scan, `work`, `harness` and `harness-work prepare|next|finish|initialize` are distinct paths. The Python package also exports graph/API/domain surfaces. [pyproject.toml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/pyproject.toml); [src/itree/cli.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py); [src/itree/__init__.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/__init__.py)

`tasks.parse_task_document` is an implemented typed parser with dedicated tests but no import/call from the current command path. Its presence is recorded as a library responsibility rather than an asserted live task scheduler. [src/itree/tasks.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/tasks.py); [src/itree/cli.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py); [src/itree/__init__.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/__init__.py); [tests/test_tasks.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/tests/test_tasks.py)

## Subsystems and ownership

Each element below has a semantic responsibility. Multiple elements may cite one large implementation file; the census assigns that file one primary owner, while the model records its internal responsibilities and calls.

### `project.commands` — Command orchestration

Cyclopts registers structural, query, diagnostics, help and harness-work commands. Entry functions parse typed repository/issue references, call graph/API services, render outcomes and choose exit statuses.

Implementation: [src/itree/cli.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py); [src/itree/__main__.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/__main__.py); [src/itree/__init__.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/__init__.py).

### `project.commands.query` — Queries, next-work selection and cross-repository scan

tree/children/path render ordered issue relationships. next walks ready work units and skips candidates with an open non-draft mergeable default-branch closing PR. scan collects repository health concurrently; triage presents orphan routing choices without automatically performing those choices.

Implementation: [src/itree/cli.py#L930-L1156](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L930-L1156); [src/itree/cli.py#L1197-L1301](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L1197-L1301); [src/itree/cli.py#L1465-L1553](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L1465-L1553).

### `project.commands.mutations` — Structural issue commands

init/new create and place issues; attach settles a possibly asynchronous parent change; detach/move alter parent and sibling ordering; absorb preserves source body with provenance before cross-linking, detaching and closing as duplicate; close accepts typed close reasons.

Implementation: [src/itree/cli.py#L318-L584](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L318-L584); [src/itree/cli.py#L668-L907](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L668-L907); [src/itree/cli.py#L1157-L1183](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L1157-L1183).

### `project.github` — GitHub transport and protocol boundary

Runs authenticated gh API subprocesses with bounded timeouts, request bodies over stdin, typed payload validation, paginated REST/GraphQL parsing, git-reference resolution, content reads and issue/milestone writes. Authentication and remote authorization are delegated to gh/GitHub.

Implementation: [src/itree/github.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/github.py).

### `project.github.reads` — Graph, issue family and content reads

Fetches all open/closed issue nodes, parents, ordered children and blockers; falls back to REST for truncated child/blocker pages. Reads issue families/comments, repository documents at one resolved commit, exact branch/tag/blob sources and recursively completes truncated repository file trees.

Implementation: [src/itree/github.py#L847-L1336](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/github.py#L847-L1336).

### `project.github.writes` — Remote mutation outcomes and parent settlement

Implements issue/subissue/comment/close operations and planned milestone effects. Planned mutations classify confirmed HTTP rejection separately from indeterminate timeout/interruption/unusable responses. settle_parent re-reads parent state and retries replacement until stability criteria are met.

Implementation: [src/itree/github.py#L572-L846](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/github.py#L572-L846); [src/itree/github.py#L1383-L1567](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/github.py#L1383-L1567).

### `project.github.pending` — Pending closing-PR detection

Combines native closing references with parsed closing keywords, accepting only open non-draft mergeable PRs targeting the repository default branch. Used by next to avoid handing out a unit already awaiting review.

Implementation: [src/itree/github.py#L104-L174](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/github.py#L104-L174); [src/itree/github.py#L1337-L1353](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/github.py#L1337-L1353).

### `project.graph` — Ordered graph construction and domain types

RepoRef, IssueRef, GithubIssue, RepoDag and TreeNode validate identities and adjacency, derive parent/root views and materialize ordered trees. traversal converts GraphQL nodes and explicitly preserves foreign children, parents and blocker states.

Implementation: [src/itree/models.py#L26-L145](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/models.py#L26-L145); [src/itree/models.py#L482-L805](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/models.py#L482-L805); [src/itree/traversal.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/traversal.py).

### `project.readiness` — Dependency readiness and deterministic traversal

Computes direct local/foreign blockers and blocked grouping ancestors, detects dependency cycles/deleted blockers using NetworkX, interleaves foreign work units at their sibling positions and yields ready leaves in stable preorder.

Implementation: [src/itree/readiness.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/readiness.py).

### `project.doctor` — Structural diagnostics and repository health

Builds a separate hierarchy graph, checks root-ledger uniqueness, reachability, parent/cycle invariants, closed parents with open descendants, milestone/backlog consistency and work-unit structure, then produces typed findings and health metrics. Routed-owner resolution is an explicit read callback.

Implementation: [src/itree/validate.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/validate.py); [src/itree/models.py#L806-L935](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/models.py#L806-L935).

### `project.contracts` — Completion contract parsing

Parses explicit itree-contract TOML fences from Markdown into typed obligation kinds, origins/owners, discharge evidence, decomposition, revalidation and independence declarations. Malformed declarations remain typed parse errors.

Implementation: [src/itree/contracts.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/contracts.py).

### `project.contract_checks` — Completion routing and declaration checks

Consumes parsed contracts across the graph to identify invalid discharges, unresolved implementation routes, required groupings lacking executable descendants, role/decomposition contradictions, duplicated derived-state labels and open revalidation triggers. This is executable diagnostic code, not a stored audit report.

Implementation: [src/itree/audit.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/audit.py).

### `project.redo_risk` — Shared-file work-order analysis

Resolves paths named in issue bodies against actual tracked-tree suffixes, examines large-unit labels, dependency reachability, readiness and recorded independence, and emits witnesses for overlapping work that can be selected before a larger rewrite.

Implementation: [src/itree/redo_risk.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/redo_risk.py).

### `project.metrics` — Configuration and proportionality metrics

Loads optional ~/.config/itree/config.toml, validates global/per-repository thresholds, checks local origin before invoking scc for code size, and emits structure questions and PR-scoping reminders. Advisory questions are distinct from structural errors.

Implementation: [src/itree/metrics.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/metrics.py).

### `project.milestones` — Milestone planning and ordered effects

Preflight validates the full snapshot, root placement, duplicate/colliding ledgers, milestone adoption and selected work-unit prior placement. Execution creates/adopts the native milestone, creates/attaches its ledger, moves units and assigns milestones in a typed effect sequence, stopping with confirmed/failed/unattempted progress at the first remote failure.

Implementation: [src/itree/milestone.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/milestone.py); [src/itree/models.py#L146-L481](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/models.py#L146-L481).

### `project.packages` — Issue work-package assembly

Loads one selected issue and comments, follows native ancestors with cycle checks, reads governing documents at a resolved revision and resolves selected citations concurrently. It renders complete packages or typed readable partial/content failures without turning unresolved sources into fabricated content.

Implementation: [src/itree/work.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/work.py).

### `project.packages.layout` — Managed section and citation parser

Validates managed Markdown section markers outside fenced code, inventories contract fences, canonicalizes HTTP(S) references and deduplicates citation aliases. Bare #N references are retained as unresolved rather than guessed into URLs.

Implementation: [src/itree/work.py#L35-L582](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/work.py#L35-L582).

### `project.packages.sources` — Pinned GitHub and external text resolution

Resolves issue/comment and blob URLs with cross-repository identities and git refs; distinguishes missing, inaccessible, binary, encoding and unsupported sources. External HTTP(S) retrieval accepts UTF-8 Markdown, text or HTML and records the final URL.

Implementation: [src/itree/work.py#L582-L827](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/work.py#L582-L827).

### `project.packages.assembly` — Governing context and readable rendering

Constructs selected/ancestor records, resolves README/AGENTS/constitution-style governing documents by role at one commit, caches already-loaded issue content and maps citations through a 16-worker pool. Rendering includes exact source content and explicit missing-source dispositions.

Implementation: [src/itree/work.py#L827-L1190](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/work.py#L827-L1190).

### `project.task_wire` — Typed task-document parser

Parses the v1 task wrapper and eight-line task records with visible/JSON ID agreement, exact declared order, local or qualified prerequisites, requirement/goal links and pending/resolved evidence. Duplicate IDs and malformed fields return TaskWireFailure. No current CLI import calls this parser; it is an implemented library surface exercised by tests.

Implementation: [src/itree/tasks.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/tasks.py); [src/itree/models.py#L1070-L1198](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/models.py#L1070-L1198); [tests/test_tasks.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/tests/test_tasks.py).

### `project.rendering` — Tree and scan presentation

Renders hierarchy/scan output, prunes closed nodes and summarizes graph shape; packaged help Markdown is loaded by CLI help commands through importlib.resources.

Implementation: [src/itree/render.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/render.py); [src/itree/cli.py#L260-L317](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L260-L317); [src/itree/ISSUE_ITREE_MAINTENANCE.md](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/ISSUE_ITREE_MAINTENANCE.md); [src/itree/PR_SCOPING.md](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/PR_SCOPING.md); [src/itree/WORKFLOWS.md](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/WORKFLOWS.md).

### `project.harness` — Harness installation and integrity evidence

Owns the installation adapter for a pinned upstream Specify distribution and the typed evidence format used to attest installed artifacts, emitted packages and provider-input comparisons.

Implementation: [src/itree/harness.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py).

### `project.harness.installer` — Collision-aware multi-harness installation

Checks managed-path ownership and prior hashes, verifies the Specify direct_url commit and console launcher, stages integrations, merges registry/state, registers the itree extension, renders Claude/Codex/OpenCode command surfaces and restores the prior default. Records effect outcomes and owned artifact hashes; cleanup delegates to trash.

Implementation: [src/itree/harness.py#L507-L1073](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py#L507-L1073).

### `project.harness.evidence` — Sealed evidence and provider-input verification

Canonicalizes and SHA-256 seals manifests, verifies path/byte/hash inventories in directories or exact Git commits, reconstructs chunk ranges, and distinguishes emitted bytes from verified model-context evidence. A provider-input port is an interface; verification requires matching captured JSON text leaves.

Implementation: [src/itree/harness.py#L166-L506](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py#L166-L506); [src/itree/harness_work.py#L963-L1017](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness_work.py#L963-L1017).

### `project.transport` — Exact package transport and lifecycle

Resolves the installed itree launcher, supervises package generation, stores immutable hashed chunks and advances an invocation cursor. prepare/next/finish return typed JSON outcomes; finish requires a full package and every verified chunk before cleanup.

Implementation: [src/itree/harness_work.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness_work.py).

### `project.transport.supervisor` — Subprocess deadlines and cleanup

Starts the installed work command in its own process session, captures stdout/stderr and wall/CPU measurements, and kills the process group on deadline or interruption. Typed outcomes distinguish spawn failure, exit, timeout, interruption and cleanup survivors.

Implementation: [src/itree/harness_work.py#L373-L524](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness_work.py#L373-L524).

### `project.transport.chunks` — Invocation store and ordered chunk protocol

Splits UTF-8 output without losing bytes, hashes chunks and source, atomically writes manifest/cursor state, validates invocation IDs/digests on next, and prevents premature/replayed/partial completion. finish returns an emission receipt and trashes the invocation directory.

Implementation: [src/itree/harness_work.py#L525-L949](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness_work.py#L525-L949).

### `project.resources` — Packaged Spec Kit extension adapters

Extension manifest supplies work/initialize commands and a session_start event. Python loaders resolve the installed itree console script from distribution metadata and exec harness-work. refresh_events.py delegates event regeneration to specify_cli.

Implementation: [src/itree/resources/speckit_itree/extension.yml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/resources/speckit_itree/extension.yml); [src/itree/resources/speckit_itree/scripts/python/work_loader.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/resources/speckit_itree/scripts/python/work_loader.py); [src/itree/resources/speckit_itree/scripts/python/initialize.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/resources/speckit_itree/scripts/python/initialize.py); [src/itree/resources/refresh_events.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/resources/refresh_events.py).

### `project.tests` — Graph, mutation, package and harness acceptance

Tests cover graph transforms/readiness, transport pagination, foreign relationships, mutation outcome classification, milestones, contract/task parsing, citation/work packages, exact chunk pacing, controller namespaces and harness integrity. Captured fixtures are test input; historical evidence/harness run artifacts are separate generated records.

Implementation: [tests/test_readiness.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/tests/test_readiness.py); [tests/test_milestone_gh_outcome.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/tests/test_milestone_gh_outcome.py); [tests/test_work.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/tests/test_work.py); [tests/test_harness_acceptance.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/tests/test_harness_acceptance.py); [tests/test_controller_namespace.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/tests/test_controller_namespace.py).

### `project.build` — Packaging and CI/release adapters

Hatchling exposes itree and pins specify-cli to a Git revision through uv. Local Just recipes delegate QC; development and scheduled ambient workflows call ai-review-ci. Release validates main/tag identity, builds distributions, creates an annotated tag and publishes a GitHub release.

Implementation: [pyproject.toml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/pyproject.toml); [justfile](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/justfile); [.github/workflows/development.yml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/.github/workflows/development.yml); [.github/workflows/ambient.yml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/.github/workflows/ambient.yml); [.github/workflows/release.yml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/.github/workflows/release.yml).

### `project.workflow` — Installed Spec Kit development workflow

Installed command prompts, shell/Python prerequisite and feature setup scripts, templates, integration state, and workflow gates support repository development. These are inherited developer tools; they are not application execution modules.

Implementation: [.specify/scripts/bash/common.sh](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/.specify/scripts/bash/common.sh); [.specify/workflows/speckit/workflow.yml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/.specify/workflows/speckit/workflow.yml); [.specify/integration.json](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/.specify/integration.json).

## Runtime and data flows

### Graph acquisition and next-work selection

gh paginates the issue graph and completes truncated relationship pages. traversal produces RepoDag with local/foreign edges and sibling ordering. readiness checks blockers and ancestors, then yields leaves in preorder. The next command queries pending closing PRs for each relevant repository and skips units already awaiting review. Query rendering consumes the graph without persisting a local issue database. [src/itree/github.py#L1230-L1382](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/github.py#L1230-L1382); [src/itree/traversal.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/traversal.py); [src/itree/readiness.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/readiness.py); [src/itree/cli.py#L1037-L1121](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L1037-L1121)

### Structural change and milestone lifecycle

Ordinary structural commands read typed references then issue explicit remote effects. attach verifies eventual parent settlement; absorb preserves body text before detaching/closing. Milestone operations first produce a validated plan from the full graph and existing milestones. Typed planned effects record prior placement and confirmed progress; a rejected or indeterminate remote effect stops execution, with no claim of rollback or atomic GitHub transaction. [src/itree/cli.py#L668-L907](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L668-L907); [src/itree/milestone.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/milestone.py); [src/itree/github.py#L572-L846](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/github.py#L572-L846); [src/itree/models.py#L146-L481](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/models.py#L146-L481)

### Diagnostic pipeline

doctor evaluates hierarchy/dependency invariants, completion declarations and optional file-overlap analysis, then adds configured proportionality questions. Contract checking parses explicit TOML declarations; redo-risk analysis uses actual repository file paths and recorded dependency/independence relationships. These executable modules compute findings from input state; no earlier audit report was consulted for this map. [src/itree/validate.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/validate.py); [src/itree/audit.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/audit.py); [src/itree/contracts.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/contracts.py); [src/itree/redo_risk.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/redo_risk.py); [src/itree/metrics.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/metrics.py)

### Exact work-package delivery

work loads the selected issue family, ancestors and governing documents, parses managed sections and resolves citations. GitHub blobs are pinned through ref resolution; unsupported/unreadable sources retain explicit dispositions. harness-work prepares that command under a deadline, hashes and stores its exact output, emits verified UTF-8 chunks in order and permits finish only after a full package is completely emitted. A receipt proves emitted bytes; provider-input comparison is a separate stronger evidence path. [src/itree/work.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/work.py); [src/itree/harness_work.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness_work.py); [src/itree/harness.py#L166-L506](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py#L166-L506)

### Integration installation

harness checks collision/ownership state and the installed Specify commit, stages Codex/OpenCode integration material, installs Claude integration, merges registry/settings and registers the packaged itree extension. It renders agent commands/events, restores the old default when applicable, records owned artifact hashes and removes staging through trash. Interrupted/failed installation returns typed partial effects rather than assuming all operations completed. [src/itree/harness.py#L507-L1073](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py#L507-L1073); [src/itree/resources/speckit_itree/extension.yml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/resources/speckit_itree/extension.yml)

### Verified interfaces

| Source → destination | Actual interface and evidence |
| --- | --- |
| `project.commands.query` → `project.graph` | Builds and materializes query graphs. tree/children/path/next/scan call build_dag and RepoDag.materialize_root. [src/itree/cli.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py); [src/itree/traversal.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/traversal.py) |
| `project.graph` → `project.github.reads` | Reads all graph nodes and foreign children. build_dag calls fetch_repo_graph, supplies list_subissues fallback and reads each foreign issue in its repository. [src/itree/traversal.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/traversal.py) |
| `project.commands.query` → `project.readiness` | Selects ready work in preorder. next iterates ready_work_units and reports blocker details if none remain. [src/itree/cli.py#L1037-L1121](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L1037-L1121); [src/itree/readiness.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/readiness.py) |
| `project.commands.query` → `project.github.pending` | Skips work awaiting a closing PR. next caches pending_closing_prs by repository and skips matching candidates. [src/itree/cli.py#L1054-L1075](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L1054-L1075) |
| `project.commands.query` → `project.rendering` | Renders tree and scan results. CLI imports render_tree/render_scan/prune_closed/shape_summary and invokes them on graph results. [src/itree/cli.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py); [src/itree/render.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/render.py) |
| `project.commands.mutations` → `project.github.writes` | Performs explicit structural effects. Structural commands invoke create/update/parent/reprioritize/comment/close operations; attach calls settle_parent. [src/itree/cli.py#L318-L907](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L318-L907) |
| `project.commands` → `project.milestones` | Preflights and executes milestone requests. milestone command reads graph/milestones, invokes preflight_milestone and executes only a validated plan. [src/itree/cli.py#L585-L667](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L585-L667) |
| `project.milestones` → `project.github.writes` | Executes typed remote effects in order. execute_milestone invokes create_planned_milestone, create_planned_issue, attach/replace and assign methods. [src/itree/milestone.py#L243-L311](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/milestone.py#L243-L311) |
| `project.github.reads` → `github` | Reads authenticated REST/GraphQL and Git content. _exec/_run_api_command run gh api; graph reads use gh api graphql --paginate. [src/itree/github.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/github.py) |
| `project.github.writes` → `github` | Mutates explicit GitHub resources. _run_mutation_command and structural methods run gh API writes and inspect returned status. [src/itree/github.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/github.py) |
| `project.github.pending` → `github` | Reads pending closing references. pending_closing_prs executes OPEN_PULL_REQUESTS_QUERY and parses its pages. [src/itree/github.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/github.py) |
| `project.commands` → `project.doctor` | Produces health and diagnostics. doctor/scan call generate_doctor_report and repo_health. [src/itree/cli.py#L1407-L1553](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L1407-L1553); [src/itree/validate.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/validate.py) |
| `project.doctor` → `project.readiness` | Checks dependency graph and next selection. generate_doctor_report imports detect_dependency_errors and compute_readiness. [src/itree/validate.py#L626-L1165](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/validate.py#L626-L1165) |
| `project.doctor` → `project.contract_checks` | Evaluates explicit obligation declarations. generate_doctor_report extends findings with audit_completion_contracts. [src/itree/validate.py#L682-L695](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/validate.py#L682-L695) |
| `project.contract_checks` → `project.contracts` | Parses declarations before semantic checks. audit_completion_contracts parses each non-PR issue body with parse_issue_contracts. [src/itree/audit.py#L20-L60](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/audit.py#L20-L60) |
| `project.doctor` → `project.redo_risk` | Checks overlap when a repository tree is supplied. generate_doctor_report calls redo_risk_questions only when repo_files is present. [src/itree/validate.py#L1065-L1069](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/validate.py#L1065-L1069) |
| `project.redo_risk` → `project.contracts` | Reads declared independence. recorded_independence parses redo_risk declarations and maps recorded files. [src/itree/redo_risk.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/redo_risk.py) |
| `project.redo_risk` → `project.readiness` | Evaluates selectable overlap. redo_risk_questions calls compute_readiness and checks blocker reachability. [src/itree/redo_risk.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/redo_risk.py) |
| `project.commands` → `project.metrics` | Adds configured structure questions and reminders. doctor loads metrics configuration/code size; write/query commands issue scoping reminders. [src/itree/cli.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py); [src/itree/metrics.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/metrics.py) |
| `project.metrics` → `utilities` | Measures only matching local checkouts. measure_code_size reads remote.origin.url with git then invokes scc if available. [src/itree/metrics.py#L108-L131](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/metrics.py#L108-L131) |
| `project.commands` → `project.packages.assembly` | Loads a selected work package. work command calls load_work_package and chooses full/readable-failure rendering. [src/itree/cli.py#L908-L929](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L908-L929) |
| `project.packages.assembly` → `project.packages.layout` | Validates selected content and extracts citations. load_work_package calls parse_issue_layout and extract_citations. [src/itree/work.py#L1051-L1190](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/work.py#L1051-L1190) |
| `project.packages.assembly` → `project.github.reads` | Loads issue family, ancestors and governing documents. load_work_package/get_repository_documents resolve family and governing context; ancestors use their qualified repository. [src/itree/work.py#L1010-L1190](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/work.py#L1010-L1190) |
| `project.packages.assembly` → `project.packages.sources` | Resolves referenced sources concurrently. ThreadPoolExecutor(max_workers=16) maps resolve_citation with a shared loaded-content cache and lock. [src/itree/work.py#L1051-L1190](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/work.py#L1051-L1190) |
| `project.packages.sources` → `project.github.reads` | Resolves qualified issues and immutable blobs. _resolve_github_issue/_resolve_github_blob call typed API/ref/content methods. [src/itree/work.py#L603-L711](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/work.py#L603-L711) |
| `project.packages.sources` → `web` | Fetches supported UTF-8 text citations. _resolve_external uses urllib.request.urlopen with timeout, media-type and encoding checks. [src/itree/work.py#L724-L762](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/work.py#L724-L762) |
| `project.task_wire` → `project.graph` | Uses shared typed task and identity records. tasks.py imports TaskDocument, TaskRecord, evidence and prerequisite types from models.py. [src/itree/tasks.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/tasks.py); [src/itree/models.py#L1070-L1198](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/models.py#L1070-L1198) |
| `project.commands` → `project.harness.installer` | Installs the requested harness surfaces. harness command calls install_harness and emits its typed outcome. [src/itree/cli.py#L159-L165](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L159-L165) |
| `project.harness.installer` → `specify` | Delegates integration and extension rendering. _specify_launcher verifies direct_url commit; _operation executes integration install/use and extension add --dev. [src/itree/harness.py#L610-L648](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py#L610-L648); [src/itree/harness.py#L866-L947](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py#L866-L947) |
| `project.harness.installer` → `project.resources` | Registers the packaged extension. _source_extension locates resources/speckit_itree; refresh-events runs the packaged adapter. [src/itree/harness.py#L775-L809](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py#L775-L809); [src/itree/harness.py#L866-L947](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py#L866-L947) |
| `project.resources` → `specify` | Refreshes extension events. refresh_events.py imports specify_cli.extensions._commands._refresh_events_and_warn. [src/itree/resources/refresh_events.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/resources/refresh_events.py) |
| `project.resources` → `project.transport.chunks` | Executes installed harness-work commands. work_loader.py and initialize.py locate itree via installed metadata/RECORD and os.execv its harness-work command. [src/itree/resources/speckit_itree/scripts/python/work_loader.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/resources/speckit_itree/scripts/python/work_loader.py); [src/itree/resources/speckit_itree/scripts/python/initialize.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/resources/speckit_itree/scripts/python/initialize.py) |
| `project.commands` → `project.transport.chunks` | Exposes prepare/next/finish/initialize. harness-work subcommands call prepare_command/next_command/finish_command/initialize_command. [src/itree/cli.py#L113-L156](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/cli.py#L113-L156) |
| `project.transport.chunks` → `project.transport.supervisor` | Captures one work-package invocation. prepare_invocation calls supervise((installed_launcher, work, issue), deadline_ms). [src/itree/harness_work.py#L651-L734](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness_work.py#L651-L734) |
| `project.transport.supervisor` → `project.commands` | Runs the installed work command. supervise receives an exact launcher and uses Popen start_new_session with captured output. [src/itree/harness_work.py#L463-L524](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness_work.py#L463-L524); [src/itree/harness_work.py#L651-L674](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness_work.py#L651-L674) |
| `project.transport.chunks` → `utilities` | Removes verified completed invocation state. finish_command calls _trash after all chunk/source checks. [src/itree/harness_work.py#L834-L926](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness_work.py#L834-L926) |
| `project.harness.evidence` → `project.transport.chunks` | Verifies exact chunk content and receipts. _verify_invocation_contents reconstructs package bytes and invokes compare_source_chunks for model-context evidence. [src/itree/harness.py#L320-L391](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py#L320-L391); [src/itree/harness_work.py#L973-L1017](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness_work.py#L973-L1017) |
| `project.harness.evidence` → `utilities` | Verifies evidence at a named Git commit. verify_manifest_commit invokes git show and git ls-tree, validates hashes/inventory, then reconstructs invocation content. [src/itree/harness.py#L437-L506](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py#L437-L506) |
| `project.harness.installer` → `harnesses` | Installs command and event integration artifacts. OWNED_COMMANDS enumerates Claude skills/settings, Codex skills/config and OpenCode commands/plugin/config. [src/itree/harness.py#L507-L545](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py#L507-L545) |
| `project.build` → `qc` | Delegates local and hosted quality tiers. Just uses ai-review-ci/ai-test-focus; development and ambient reusable workflows call _qc.yml. [justfile](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/justfile); [.github/workflows/development.yml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/.github/workflows/development.yml); [.github/workflows/ambient.yml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/.github/workflows/ambient.yml) |

## Persistence, configuration, and lifecycle

Authoritative issue/comment/milestone/PR state is remote. Metrics configuration is local TOML. Installation persists integration manifests and .specify/itree-harness-state.json. Package transport stores per-invocation process/distribution records, exact source, chunks, manifest, cursor and start time under an environment-selected or temporary root; writes use atomic replacement and successful finish removes the invocation directory. [src/itree/github.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/github.py); [src/itree/metrics.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/metrics.py); [src/itree/harness.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py); [src/itree/harness_work.py#L558-L926](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness_work.py#L558-L926)

No token vault or server authorization middleware is implemented here: gh owns authentication and GitHub enforces permissions. Process supervision, path/manifest checks, exact distribution identity and digest validation form the local execution/integrity boundaries. The tool is command-driven; only repository CI has a scheduled ambient trigger. [src/itree/github.py#L508-L641](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/github.py#L508-L641); [src/itree/harness.py#L392-L506](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py#L392-L506); [src/itree/harness_work.py#L373-L524](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness_work.py#L373-L524); [.github/workflows/ambient.yml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/.github/workflows/ambient.yml)

## External delegation and inherited behavior

The pinned upstream Specify dependency owns integration rendering and registration behavior. This repository owns the extension manifest/prompts/loaders and installation orchestration. NetworkX, Pydantic, Cyclopts, MarkdownIt and YAML parsing remain library boundaries. Installed .specify scaffolding is inherited development tooling. [pyproject.toml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/pyproject.toml); [src/itree/harness.py#L610-L648](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py#L610-L648); [src/itree/resources/refresh_events.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/resources/refresh_events.py); [.specify/integration.json](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/.specify/integration.json)

External agent runtimes and provider request capture are not implemented by the protocol interfaces. EvidenceLevel distinguishes chunk emission from model-context verification, and model-context claims require actual captured provider input to match exact chunk text and order. [src/itree/harness.py#L166-L286](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness.py#L166-L286); [src/itree/harness_work.py#L328-L355](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness_work.py#L328-L355); [src/itree/harness_work.py#L973-L1017](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/src/itree/harness_work.py#L973-L1017)

## Build, test, and deployment ownership

Tests cover local graph and parser logic, captured GitHub payloads, mutation outcome boundaries, native process/launcher behavior and harness acceptance. Historical evidence artifacts are excluded from the implementation census and were not used as architecture facts. This documentation task did not run live issue reads/writes, worker/harness installation or repository test workloads. [tests/test_gh_transport.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/tests/test_gh_transport.py); [tests/test_harness_acceptance.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/tests/test_harness_acceptance.py); [tests/test_work.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/tests/test_work.py); [tests/test_tasks.py](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/tests/test_tasks.py)

Build is uv/Hatchling. Local and hosted quality execution delegates to ai-review-ci. Release has explicit tag/version/main checks and builds assets before creating the Git tag and release. The documentation bundle itself is validated/exported with native LikeC4. [pyproject.toml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/pyproject.toml); [justfile](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/justfile); [.github/workflows/development.yml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/.github/workflows/development.yml); [.github/workflows/release.yml](https://github.com/dzackgarza/itree/blob/97b947ba25e895f2820328338c55240122f9ac25/.github/workflows/release.yml)

## Source coverage

The pinned tracked tree contains **127 paths**. The source census contains **106 implementation, configuration, build, test, and runtime-content paths**. The remaining **21 paths** are classified explicitly below. Counts come from the complete tracked tree before source filtering; this is ownership coverage, not a claim that every line was executed or individually inspected.

| Included role | Paths |
| --- | ---: |
| build-configuration | 9 |
| dependency-lock | 1 |
| implementation | 18 |
| inherited-development-tooling | 22 |
| runtime-help-content | 5 |
| runtime-integration-resource | 4 |
| test | 30 |
| test-fixture | 16 |
| typing-support | 1 |

| Excluded path or prefix/pattern | Paths | Classification and reason |
| --- | ---: | --- |
| `evidence/` | 12 | generated-evidence: Captured historical harness runs, not executable implementation; integrity verification code is mapped separately. |
| `root documentation` | 4 | documentation: Repository prose/edit instructions; packaged runtime help remains included. |
| `specs/` | 5 | specification: Feature design documents, not current application modules. |

The census pins each tracked blob and assigns one fully qualified model owner. Generated implementation remains included with its own role. External libraries and services are boundary elements, not counted as repository-owned source. Historical issue discussions, pull-request discussion, complaints, and earlier audits were not used as architectural evidence.

## Regenerating the standard views

From the repository root:

```bash
npx --yes likec4@1.61.1 validate --max-warnings 0 docs/architecture
npx --yes likec4@1.61.1 export markdown docs/architecture
npx --yes likec4@1.61.1 export json --pretty --skip-layout -o docs/architecture/model.json docs/architecture
```

Validation for this documentation change checks the LikeC4 model and its exports. No application workload or live service operation is needed to regenerate these views.
