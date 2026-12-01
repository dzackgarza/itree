# Feature specification: Account-wide ordered issue tree

**Status:** Proposed product contract (2026-12-01). This specifies the requested architecture, not a claim about the current implementation.

**Maintainer request:** Extend itree to organize a fleet of repositories in one account-wide priority order, such that itree selects the next substantive work unit and its owning repository. Use the simplest native representation. Do not duplicate a priority or dependency graph into another application or maintain a synchronization process.

**Goal:** NS-001 of the [constitution](../../.specify/memory/constitution.md), generalized from a repository to an account. NS-002 and NS-003 continue to apply unchanged: the original issue owns its work package, and acceptance of that issue requires evidence.

## Architecture and domain model

There is one authoritative ordered issue tree for an enrolled GitHub account. GitHub repositories identify ownership of implementation, not boundaries of scheduling. The account ledger is an ordinary grouping issue in a repository of that owner. Its descendants can belong to any repository of that owner permitted by the native API. A repository may have many disjoint branches in the account tree; a grouping may contain work owned by several repositories. A work-unit issue remains a leaf and retains its existing body, comments, acceptance contract, Spec Kit tasks, and native issue state.

Let V be the issues reachable from the account root. The model comprises:

- T: the rooted tree on V, with an ordered sequence of children at each grouping, given by native GitHub sub-issue relationships and sibling positions.
- D: the native directed blocking relation, whose endpoints may include issues outside V. An edge from a dependent issue to its blocker denotes a prerequisite, not priority.
- repo: V -> repositories, the current GitHub repository of each issue. A node has one implementation-owning repository; it does not acquire another owner when moved in T.

Use GitHub issue identity for graph keys and resolve qualified OWNER/REPO#N references for display and commands. Never key a multi-repository graph by issue number alone. Derive ancestor paths, subtree membership, priority and readiness from live native state. A foreign sub-issue is a real node, not an opaque terminal reference. No routing contract is needed merely to represent foreign parentage.

Root discovery: use an explicitly distinguished native account-ledger issue (proposed marker: the single parentless grouping with label `itree:root` in the owner's repositories; an explicit qualified root reference can locate it directly). A root reference or marker identifies the tree, not an additional order or inventory. Require unambiguous root resolution; do not silently choose among multiple roots or treat an inaccessible root as empty. The repository holding the ledger is not a new priority service. Do not mandate a particular repository name.

Example (illustrative qualified issue references):

```text
owner/portfolio#1  Ledger: Account
├── owner/cas-dsl#12  Foundational categories
│   ├── owner/cas-dsl#15
│   └── owner/sage-extensions#32
├── owner/itree#8
├── owner/formalization-corpus#21
└── owner/cas-dsl#24
```

The sole stored priority order is the native sibling order. The grouping structure expresses strategic priorities and milestones, including the ability to interleave individual work units from different repositories. Merely attaching repository roots makes each repository a contiguous initial block; it is a migration, not a restriction on the resulting tree.

### Selection semantics

Let P be the depth-first, left-to-right sequence of work-unit leaves of T. Let E be the eligible leaves according to the existing itree readiness contract (open work unit, reachable through admissible open grouping ancestors, native blockers on the work unit and its ancestors satisfied, and existing relevant validity conditions). Apply those conditions across repository boundaries without changing their meaning. A blocker outside the account tree still has its actual GitHub state; do not require it to be enrolled to affect readiness.

For any scope S, the queue is the restriction of P to E intersect S. The next unit is the first element, if one exists. An account scope contains every leaf; a repository scope contains leaves whose current owning repository equals the requested repository; an issue scope contains the specified issue and its descendants (a selected leaf can be its own singleton scope). Evaluate ancestor readiness in the full tree even if the ancestor is outside the requested scope.

This yields a unique next unit for a fixed valid snapshot with eligible work, because each leaf occurs once in the ordered tree. Restricting a sequence preserves relative order: the repository queue is exactly the global eligible queue filtered by that repository, not a second ranking. Closing a unit removes it from eligibility; reopening or inserting a unit lets it participate at its existing or newly chosen native position. Reprioritizing a unit or grouping changes traversal immediately after the native mutation is observed. Order alone never creates a dependency, and a blocked earlier branch does not prevent unrelated eligible later work.

`next` is a read-only selector, not a destructive dequeue, assignment, or exclusive claim. The existing work/close loop remains the execution boundary. Two concurrent reads may return the same unit. Exclusive dispatch, if required, must use an actual claim mechanism rather than pretending that a read is atomic reservation; this feature does not introduce a worker manager.

### Sources of truth

| Native surface | Responsibility |
| --- | --- |
| Sub-issue parentage and ordered children | Single hierarchy and priority |
| Issue dependencies | Whole-work-unit prerequisites |
| Repository identity | Implementation ownership |
| Native milestone | Repository release membership |
| Labels | Existing type/size/complexity/deferral classification; account-root discovery only if needed |
| Open/closed state | Existing lifecycle |
| Issue body and comments | Original request, acceptance, work package and evidence |

Do not add GitHub Projects, global rank labels, scores, synthetic routing issues, duplicated issue nodes, priority/dependency manifests, persisted queue tables, a daemon, or reconciliation/synchronization services. Labels may inform a maintainer's substantive ordering judgments but cannot override native sibling priority. An in-memory graph or derived cache must not become an independent source of truth. Do not infer global priorities from repository names, issue creation time, recent activity, or size alone.

### Implementation shape

CLI -> scope/root resolution -> one ordered issue graph and shared traversal/readiness/validation -> existing GitHub adapter.

Generalize the existing repository graph loader to resolve native parent/child edges across repositories, preserving sibling order and pagination. Reuse the existing issue model, readiness checks, diagnostic catalog, and mutators. The implementation may batch or lazily retrieve graph data, but must never skip a potentially higher-priority unit because its graph or blocker state was not loaded. Distinguish an empty eligible queue from an incomplete or inaccessible graph; do not report the latter as DONE. No account-wide optimization may change the ordering semantics or introduce a second graph owner.

Public examples (proposed interface, preserve existing qualified-reference commands):

```sh
itree next OWNER
itree next OWNER/REPO
itree next OWNER/REPO#N
itree tree OWNER
itree tree OWNER/REPO
itree doctor OWNER
itree move OWNER/REPO#N --under OWNER/OTHER#P --before OWNER/THIRD#S
itree work OWNER/REPO#N
itree close OWNER/REPO#N --reason completed
```

An account-scoped result contains the qualified issue reference (and machine-readable repository and issue identity), sufficient to work on the correct repository without another selection step. Preserve repository-scoped CLI behavior for standalone, not-yet-enrolled trees; once enrolled, a repository scope is a projection of the account tree even when its old root no longer exists as a separate subtree. Do not fall back to a local root for an enrolled repository when account graph retrieval fails. Keep issue-local task selection (`next --within`) distinct and unchanged. Account, repository and subtree projections use the same underlying traversal; tree rendering retains the ancestor context needed to explain priority and blockers without manufacturing another tree.

## User scenarios and testing

### US1. Select across the whole fleet (NS-001)

A maintainer builds the illustrative tree with no new scheduling metadata other than root identification. With all units open and ready, account next returns cas-dsl#15. Close that unit under the existing acceptance contract; the next result is sage-extensions#32. Close that unit; the next result is itree#8. Continue until formalization-corpus#21 and then cas-dsl#24. A repository-filtered selection returns the same relative order for its own leaves, even when those leaves occur in disjoint parts of the tree. A second client with no local state observes the same order from GitHub. Check human-readable and JSON results.

### US2. Native priorities and prerequisites (NS-001)

Put a cross-repository leaf first and block it by a later native issue. Global next returns the first eligible later leaf, not the blocked one. Closing the blocker makes the earlier leaf selectable. Repeat with an open blocker on a grouping whose descendants belong to two repositories; the blocked descendants must not leak into any repository or subtree projection. Include a blocker outside the scheduling tree. Change a native sibling position directly in GitHub; the next command observes the new order without any import or synchronization. Moving a grouping moves its subtree as a block, without changing native blocker edges or repository identity. Reopen an issue and verify its priority is again derived from its location.

### US3. Add and move ordinary issues (NS-001, NS-002)

Create an issue in repository A under a grouping in repository B using the existing guided placement rules. Inspect its actual native parent and sibling position, ensure its repository remains A, and select it at its new global position. Reparent a work unit between different repositories' grouping issues and verify the resulting native parent and ordering. Its original issue body, comments, ownership, and dependencies survive. Reject a child under a work-unit leaf, a cycle, an invalid sibling target, and a different owner's parent/child relationship before writing. Show that foreign descendants are traversed recursively, not selected as grouping leaves. No mirrored node is created.

### US4. Adopt existing repository trees without losing work (NS-001, NS-002)

Create one account ledger and attach existing repository root ledgers in the maintainer's chosen order. Verify the same issues, internal sibling orders, blockers, milestones, issue bodies, and open work exist afterward. Existing repository-root ledgers become ordinary groupings and may later be moved or reorganized. Move one leaf outside its former repository-root branch and verify it remains visible in both global and repository-scoped traversal. Add a new managed issue via normal placement and show it enters the queue without another membership write. Account scan discovers candidate owned repositories and exposes not-yet-enrolled trees and orphaned work; repositories not managed by itree are distinguished rather than silently enrolled, and inaccessible data are reported.

### US5. Validation and failure behavior (NS-001, NS-003)

Check that the account doctor detects multiple account roots, duplicate/cyclic ancestry, open work hidden under a closed grouping, unresolved required edges, and open managed issues unreachable from the account root. Check dependency-cycle diagnostics including dependencies inherited through a grouping across repositories; never manufacture dependency edges from priority. Distinguish invalid or incomplete reads from a genuinely exhausted tree. Use repeated issue numbers in different repositories, nested foreign groupings, and paginated child/blocker results to exercise identity and completeness. Validate the actual GitHub hierarchy limits before structural mutations; reject unrepresentable changes without claiming success. On partial or ambiguous writes use the existing confirmed-prefix/live-reread recovery contract, not a shadow order. Preserve current doctor/maintenance severity semantics.

## Functional requirements

| ID | Requirement | Acceptance |
| --- | --- | --- |
| FR-001 | One native, account-rooted ordered tree; globally identified issue nodes; recursive cross-repository edges; no duplicate graph or scheduler. | US1, US3, US4 |
| FR-002 | Deterministic shared preorder selection, with repository and subtree scopes as restrictions; qualify the selected issue and repository. | US1, US2 |
| FR-003 | Apply existing readiness to the full ancestor chain and native dependencies, including external blockers; retain the distinction between readiness and order. | US2, US5 |
| FR-004 | Generalize native placement, reparenting, reprioritization, and inspection while preserving the existing leaf rule, work ownership, and closure/evidence contract. | US2, US3 |
| FR-005 | Enroll existing managed trees via native parentage without loss, duplication, or changes to internal priority; identify unenrolled/orphaned work and support existing standalone use. | US4, US5 |
| FR-006 | Generalize validation, complete graph retrieval, failure reporting and recovery across repositories. Enforce GitHub permission, ownership and hierarchy limits. | US3, US5 |
| FR-007 | Keep native release metadata repository-scoped. Update the existing direct-root milestone and backlog placement rules to distinguish repository release grouping from account-tree ancestry. A global priority move must not implicitly create/rename milestones, transfer issues, or alter unrelated release membership; explicit moves into a release grouping must obey the existing release contract and reject incompatible repository assignments before mutation. | US3, US4, US5 |
| FR-008 | Amend the organization model, constitution Principle I, CLI help and issue-owned execution contract consistently as part of delivery. Account-wide selection must be the general case, not an independently maintained second mode. Preserve existing Spec Kit issue-owned workflow and independent acceptance requirements. | US1–US5 |

## Platform constraints and migration decisions

GitHub's [sub-issue API](https://docs.github.com/en/rest/issues/sub-issues) provides native same-owner attachment, replacement of an existing parent, reading children and reprioritization. Its [issue-dependency API](https://docs.github.com/en/rest/issues/issue-dependencies) provides native blocker relationships. The [documented hierarchy limits](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/adding-sub-issues) are 100 direct children per parent and eight levels of nested sub-issues. Migration must preflight these limits against the actual existing trees. Use genuine groupings/reorganization when necessary, not a chain of proxy issues or parallel ordering. Do not silently exclude a branch to fit a cap.

Prove with the authenticated API which mixed-visibility relationships (public/private) the selected account and permissions permit, and check that attaching does not disclose confidential work. The account ledger location/visibility must be suitable for the intended fleet. A platform rejection is a concrete representability constraint, not justification to silently downgrade the feature to a partial queue. Do not begin real fleet migration until the actual required relationships and visibility are established. No live cross-visibility migration is claimed by this specification.

The current [organization model](../../src/itree/WORKFLOWS.md) treats foreign sub-issues as terminal boundaries and places release ledgers directly under a repository root. Those are existing implementation/model invariants to replace where they conflict with the generalization. The native API and existing execution contract remain the foundations. The current constitution still states one tree per repository; FR-008 requires the maintainer-approved amendment on delivery rather than misrepresenting that invariant as already implemented.

## Success criteria

- SC-001: One native account tree demonstrably interleaves work across repositories. Given a valid snapshot, global, repository, and subtree selections agree exactly with the specified sequence restrictions.
- SC-002: Closing/reopening an issue, creating/reordering/reparenting a native sub-issue, and changing a native blocker produce the prescribed next result from a fresh client, with no extra order, membership, or dependency write.
- SC-003: All enrolled work retains its original identity, ownership, acceptance contract, dependencies and applicable release metadata. No outstanding work vanishes through repository projection, migration, or a failed read.
- SC-004: Public CLI acceptance covers the five scenarios, including native cross-repository writes and live read-back; malformed and unreadable graphs are not reported as exhausted. Pure cases supplement rather than replace live acceptance of the native boundaries.
- SC-005: The architecture has exactly one persistent source of priority and dependency truth (GitHub Issues). No separate application, sync job, service, or priority metadata is required to maintain the fleet.

## Spec Kit delivery ownership

This file is the durable product specification, analogous to [001-issue-owned-execution](../001-issue-owned-execution/spec.md). Active delivery plans, tasks, acceptance evidence and progress must be held on the actual owning work-unit issue(s) in the itree tree under [CONTRIBUTING.md](../../CONTRIBUTING.md), not duplicated in a repo-local tracker. Use this contract at intake; do not create an independent queue or planning system to implement it.
