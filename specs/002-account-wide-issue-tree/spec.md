# Feature specification: Account-wide ordered issue tree

**Maintainer decision (2026-12-01):** One tree. Each node is a GitHub issue and therefore already knows its repository. The global and repository-local orders are views of that same tree. This supersedes both the earlier separate Projects proposal and the intermediate merge-agenda proposal.

**Goal (NS-001):** Organize the substantive work of an account in one manually editable priority order and select the next work unit together with its owning repository. Preserve NS-002 and NS-003: the original issue owns its work package, acceptance and evidence.

## Model

For an enrolled account, there is one native ordered rooted GitHub issue tree T. Its root is an account ledger, an ordinary grouping issue in a repository of the account. Every other node is an ordinary issue in an enrolled repository. A grouping may have children in different repositories. Work units remain leaves. Existing repository root ledgers may remain grouping nodes within T; they are not independent roots of separately maintained trees.

The model uses exactly the existing native primitives:

- Issue identity and repository ownership (the repository attribute of the issue).
- Native sub-issue parentage and ordered children, including same-owner cross-repository relationships.
- Native blockers, issue state, labels, milestones, bodies and comments.

Use stable GitHub issue identities internally and qualified OWNER/REPO#N references externally. A foreign child is a real node of the same tree, traversed recursively. Native sibling order is the only stored priority. Dependencies remain separate from priority. Repository identity determines implementation ownership, not priority or ancestry.

Resolve the account root using the existing ledger convention: exactly one parentless, open issue titled `Ledger: OWNER` (case-insensitive owner match, exact title form) in the owned repositories. A qualified reference to that issue may bypass discovery but not root validation. Existing `Ledger: OWNER/REPO` titles identify repository ledgers, not account roots. Use the native issue inventory and parent relationships to discover these ledgers, with complete pagination; multiple account roots, a closed or parented account ledger, or an incomplete discovery are explicit errors. There is no registry or additional label.

A repository is enrolled when at least one of its issues is reachable from the account ledger; existing repository ledgers are retained at adoption so an empty enrolled repository still has a native witness. An owned repository with a standalone repository ledger and open work outside the account root is not yet enrolled: report it and its work for native placement rather than silently presenting an incomplete account queue as complete. All planned open issues in enrolled repositories must be reachable; unmanaged issue inventories are reported by scan, not arbitrarily promoted to executable work. Retain the repository ledger if the repository is to remain enrolled with no other nodes. If a repository has no retained native witness, no previous enrollment may be inferred. No second membership state is maintained.

Example (illustrative):

```text
owner/portfolio#1  Ledger: Account
├── owner/A#10  Foundations
│   ├── owner/A#11  Work unit
│   ├── owner/B#21  Work unit
│   └── owner/A#12  Work unit
├── owner/B#22  Work unit
└── owner/A#13  Work unit
```

Global work-unit order: A#11, B#21, A#12, B#22, A#13.
Repository A's order: A#11, A#12, A#13.
Repository B's order: B#21, B#22.

## Repository views

A repository view is the restriction of the account tree to nodes whose repository is the selected repository. This is a projection, not another stored tree.

Precisely, retain the nodes with the selected repository attribute. Connect each retained node to its nearest retained strict ancestor, if one exists; when none exists, display it as a top-level node of the projected forest (or under a purely presentational virtual root). Preserve the inherited preorder of the retained nodes and their original grouping/work-unit types. This amounts to contracting omitted ancestors in the view; it does not change native parentage. Foreign ancestors may be shown as context, but do not become local issues or duplicate work. A retained grouping without retained work-unit descendants is not reclassified as a work unit. For example, if A#10 contains B#20 which contains A#11, the A projection connects A#10 directly to A#11, with A#11 at its inherited preorder position; it is still actually parented by B#20.

This definition handles the fact that a repository's nodes need not form a connected native subtree. In the example, A#10 has A#11 and A#12 as projected children, followed by A#13 at the top level; B#21 and B#22 appear as two top-level work units in B's view.

The existing repository hierarchy and order are preserved when its original root is first attached to the account ledger. Thereafter the repository view is determined solely by the global tree's actual hierarchy and order, not a frozen copy of the pre-enrollment tree. A move can change its projected hierarchy; that is the same native edit seen through two views.

## Selection

Let P be the depth-first, left-to-right sequence of work-unit leaves of T. Let E be the leaves satisfying the existing itree readiness contract, evaluated on the full native graph: open executable issue, admissible grouping ancestors, satisfied native blockers on the unit and ancestors, and relevant validity conditions. A native blocker outside T still has its actual GitHub state.

For a scope S, return the first element of P restricted to E intersect S. If none exists, distinguish (1) DONE: complete read, no open work unit in S; (2) BLOCKED: complete read, open work units in S but none eligible, with blocker/ancestor references; (3) INVALID/INCOMPLETE: malformed or insufficient graph/root/permission data, or known unplaced work that makes an account-wide answer incomplete. Do not convert missing state into a closed issue or report DONE for the latter cases. Return a qualified result and the corresponding machine-readable outcome; a failed read that could hide earlier eligible work must not return a later issue as next. The account scope includes all leaves; repository scope R retains exactly those leaves owned by R; subtree scope retains the leaves under the selected native issue. All use the same selector. In particular, repository filtering must not remove an inherited foreign ancestor blocker before readiness is computed.

**Order invariant:** the repository-ready sequence is the global-ready sequence restricted to that repository. This follows immediately from the definition of restriction: filtering a sequence preserves relative order, and filtering by readiness and repository commutes. If global next selects issue i owned by R, repository next R selects i on the same valid read state: any earlier eligible R issue would also precede i globally, a contradiction.

Closing a work unit changes its eligibility, not its ordering position. Reopening, inserting, moving or reprioritizing an issue affects both views from the same native state. There is no destructive pop, duplicated completion state, exclusive work claim or new worker manager. Priority alone is never a dependency.

## Manual ordering and architecture

Use the existing native `itree move`, `attach`, `detach`, and guided `new` operations, generalized to cross-repository nodes of the account tree. `itree new OWNER/A TITLE --under OWNER/B#P` creates the issue in A and attaches it to B#P; the parent-only shorthand continues to create in its parent's repository. A repository argument never silently changes to the parent's repository. Before any structural write, validate the root/domain, parent type and openness, child identity, same-owner relation, cycle/depth/child limits, native sibling target and permissions that can be established. Reject a sibling outside the requested native parent before reparenting. Re-read actual parent and sibling position after writes; on ambiguous/partial failure preserve and report the confirmed prefix, then recover from live state. A maintainer orders siblings and moves issues or grouping subtrees in the one tree. Its preorder is the global linear order; each repository's linear order is the restriction of that preorder. A grouping's descendants move together when the grouping is moved.

Repository-local commands also edit that same native tree. When a projected parent or sibling relationship skips foreign ancestors, it is not a native relationship for mutation purposes: resolve the intended concrete native parent and sibling position, and ask for explicit placement when ambiguous. Never create a second local sibling order. Cross-repository moves do not transfer an issue to a different repository or implicitly modify unrelated blockers or release metadata.

The implementation is the existing CLI, scope/root resolution, one tree loader/traversal/readiness/validation core, and the existing GitHub adapter. Generalize the existing `RepoDag` and `TreeNode` (including `path_to`) rather than add a second graph model. Key every node, edge, diagnostic witness and path by GitHub issue identity, not repository-local issue number. `GithubIssue.repository_slug` already supplies repository ownership. Remove the foreign-leaf special case in `work_order` and the parent-only foreign readiness shortcut in `first_ready_work_unit`; use ordinary preorder and the same readiness computation for every actual node. Preserve native sibling order and complete pagination. Use repository-qualified identities for native milestone and file-path comparisons; the same number, milestone title or path in unrelated repositories is not the same object. Both global and local views use the same graph and selector. Do not report DONE from an incomplete or unreadable graph.

Proposed command shape:

```sh
itree tree OWNER
itree next OWNER
itree doctor OWNER
itree tree OWNER/REPO
itree next OWNER/REPO
itree next OWNER/REPO#N
itree move OWNER/A#12 --under OWNER/B#P --before OWNER/B#S
itree work OWNER/A#12
itree close OWNER/A#12 --reason completed
```

Return the actual selected issue's qualified reference and repository in human and machine-readable results. Existing issue-local task selection (`next --within`), work packages and acceptance remain unchanged. Reuse the standalone repository mode for repositories not yet enrolled; never silently fall back to it when a known account-tree read fails.

There is no global agenda, merge schedule, priority score, rank label, GitHub Project, duplicated tree, proxy issue, synchronized manifest, persistent expanded queue, database, or synchronization service. The account ledger and native sub-issue edges are the only additional structural information needed.

## Adoption and native constraints

Attach existing native repository roots beneath the account ledger in the maintainer's chosen order. Preserve all existing internal parentage, sibling order, issue identity, dependencies, bodies, comments, state and milestones at adoption. Reorganize the one tree thereafter using normal native moves. Existing repository ledgers are ordinary groupings, not requirements that all issues of a repository must remain in one contiguous branch.

Respect the native GitHub [sub-issue API](https://docs.github.com/en/rest/issues/sub-issues), [issue-dependency API](https://docs.github.com/en/rest/issues/issue-dependencies), and [hierarchy limits](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/adding-sub-issues). Same-owner cross-repository attachment works in all four public/private directions with authorized access: the [live platform probe](https://github.com/dzackgarza/itree/issues/81#issuecomment-7313801903) verified native parent and children read-back and anonymous visibility. A restricted reader can observe an empty child list or a missing parent even when the native relationship exists. Account-wide selection requires authorization covering the intended scheduling domain; it cannot promise complete global discovery with a token that hides repositories or relationships. Preflight permissions and actual direct-child/nesting limits before adoption or moves. If a required relationship is not representable, report the concrete constraint; do not silently omit work or introduce a shadow order. Preserve the existing mutation recovery contract: reread live state after an ambiguous or partial write.

Native milestones remain repository-scoped release metadata, independent of scheduling ancestry. Identify a milestone by (repository identity, native milestone number), not title alone. A `Milestone: TITLE` or `Backlog` grouping is a grouping in the one tree, not a release-membership assertion about every descendant. The existing `milestone` convenience command may explicitly create/adopt a native milestone, create/place its grouping, and assign supplied issues in that milestone's repository, with the current preflight and confirmed-prefix recovery contract. Its grouping parent may be any admissible grouping in the domain; supplied issue ownership must match the milestone's repository. Ordinary `move`, `attach`, `new`, and reprioritization neither infer nor clear release membership. The former direct-root restrictions and W040/W041 ancestry-derived milestone mismatch/missing-ledger checks are superseded: validate explicit milestone operations and actual native repository-qualified membership, not an additional tree encoding release assignments. Existing milestones, grouping issues and assignments survive adoption.

## User scenarios and acceptance

### US1. One manually ordered global tree (NS-001)

Create the example tree using actual native cross-repository parentage. With all leaves open and ready, global next returns A#11. Close it through the existing work-unit contract; global next returns B#21, then A#12 after B#21 closes, then B#22, then A#13. Confirm repository views are exactly the restrictions shown above, including disjoint branches and projected ancestry. A second client with no local state sees the same order. Verify qualified JSON output.

### US2. Manual ordering from either scope (NS-001)

Reprioritize B#21 relative to its native siblings. Both the global view and B's view reflect the new native state; neither uses a second write. Reorder A's work through the repository-scoped command using an actual native placement, and verify the global order reflects it. Move a grouping as a block. Test a projected sibling pair that is not a native sibling pair: no ambiguous or invalid mutation occurs. Verify no issue transfer, unintended dependency/milestone write, or stored local/global rank is needed. Reject an invalid sibling target before the first mutation, including when a reparent would otherwise succeed. Insert a new issue in A explicitly under a grouping in B; verify its actual repository A, qualified parent B, native position and visibility in both views, without another membership or order write. Test same-title milestones in A and B and a priority move of an issue with an assigned milestone; the native assignments remain unchanged.

### US3. Readiness in the full tree (NS-001)

Put a blocked foreign leaf before a ready leaf. Verify selection skips it until its blocker closes. Block a grouping in repository A containing descendants owned by B; B's filtered view must not permit work hidden by the omitted ancestor. Test a blocker outside the account tree, reopening a unit, and a foreign grouping with no executable local descendants. Every repository-ready order must equal the corresponding restriction of the global-ready order. Add A#10 → B#20 → A#11 with another A leaf after this branch. Check both projected parentage and inherited readiness when B#20 is blocked or closed; closing its blocker must restore A#11 before the later A leaf.

### US4. Adopt existing trees (NS-001, NS-002)

Attach repository roots beneath the account ledger in an explicitly chosen order. Verify all original native internal relationships, sibling positions, issue contents, state, milestones and blockers. Compare repository projections before and after attachment. Then move a work unit into another repository's grouping; observe its new account position and its correct owning-repository projection. Verify work and close operate on the original owning issue. A new managed issue filed normally is visible without further enrollment metadata.

### US5. Validation and failure behavior (NS-001, NS-003)

Generalize `doctor` and `scan` for the account: ambiguous roots, unreachable managed open issues, duplicate/cyclic ancestry, hidden open descendants, dependency inconsistencies, unreadable required edges, actual native limits and invalid placement. Distinguish unmanaged repositories, not-yet-enrolled trees, open-but-blocked work and incomplete reads from a genuinely exhausted account tree. Demonstrate ambiguous or inaccessible account-root discovery and a detached issue in an enrolled repository. Verify an empty enrolled repository remains detectable through its reachable ledger. Exercise public/public, private/private and mixed-visibility same-owner native parent-child combinations on disposable test issues, reading back parent and child relations as the authorized caller and checking visibility from an appropriately restricted caller. No real private work may be exposed; a rejected required combination is an unresolved platform constraint, not successful fleet adoption. Exercise identical issue numbers in different repositories, nested foreign groupings and paginated relationships. Verify actual GitHub mutations and existing error recovery, not just exit status. No malformed or inaccessible higher-priority branch may silently disappear.

## Requirements

| ID | Requirement | Acceptance |
| --- | --- | --- |
| FR-001 | Use one native account-rooted ordered tree of repository-owned issues, with recursive cross-repository traversal and unique issue identity. | US1, US4 |
| FR-002 | Derive global and repository-local hierarchy/order from that tree. Preserve preorder under projection, including disjoint native branches. | US1, US2 |
| FR-003 | Use shared traversal and full native readiness before scope filtering; return actual qualified work ownership. | US1, US3 |
| FR-004 | Permit manual native ordering and placement from both scopes, with no duplicate ordering writes or state. | US2 |
| FR-005 | Adopt existing repository trees preserving their native contents and order; preserve issue-owned execution and repository-scoped release semantics. | US4 |
| FR-006 | Generalize existing graph retrieval, validation, native limit checks, diagnostics and recovery across repositories. | US3, US5 |
| FR-007 | Align constitution Principle I, organization model, CLI help and issue-owned execution contract with this model. Eliminate the repository boundary as a traversal boundary in enrolled trees. | US1–US5 |

## Success criteria

- SC-001: One native tree supports the stated global order and exact repository projections.
- SC-002: Editing native order, intake, closing/reopening or changing dependencies affects all views without synchronization or duplicate priority writes.
- SC-003: Adoption preserves existing repository trees and work contracts; later cross-repository placement preserves actual issue ownership.
- SC-004: All scenarios pass at the public CLI boundary, with native GitHub read-back for actual mutations and explicit handling of unreadable graph data.
- SC-005: There is exactly one stored hierarchy/priority order. No separate global queue or separate repository ordering mechanism exists for enrolled repositories.

## Spec Kit delivery ownership

This is the durable product specification. The [contribution workflow](../../CONTRIBUTING.md) places active delivery plans, tasks and evidence on actual owning work-unit issues. The [constitution](../../.specify/memory/constitution.md) now establishes this model. Converge the existing [organization model](../../src/itree/WORKFLOWS.md), CLI help, README and issue-owned execution contract with it as part of delivery. The currently shipped repository-scoped loader does not yet implement this model. No live account migration or runtime implementation is claimed here.
