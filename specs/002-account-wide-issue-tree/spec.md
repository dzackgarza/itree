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

Resolve the account root unambiguously, by its qualified issue reference or a unique account-ledger marker. Root identification is not a repository inventory, rank, or additional ordering mechanism.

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

Precisely, retain the nodes with the selected repository attribute. Connect each retained node to its nearest retained strict ancestor, if one exists; when none exists, display it as a top-level node of the projected forest (or under a purely presentational virtual root). Preserve the inherited preorder of the retained nodes and their original grouping/work-unit types. This amounts to contracting omitted ancestors in the view; it does not change native parentage. Foreign ancestors may be shown as context, but do not become local issues or duplicate work. A retained grouping without retained work-unit descendants is not reclassified as a work unit.

This definition handles the fact that a repository's nodes need not form a connected native subtree. In the example, A#10 has A#11 and A#12 as projected children, followed by A#13 at the top level; B#21 and B#22 appear as two top-level work units in B's view.

The existing repository hierarchy and order are preserved when its original root is first attached to the account ledger. Thereafter the repository view is determined solely by the global tree's actual hierarchy and order, not a frozen copy of the pre-enrollment tree. A move can change its projected hierarchy; that is the same native edit seen through two views.

## Selection

Let P be the depth-first, left-to-right sequence of work-unit leaves of T. Let E be the leaves satisfying the existing itree readiness contract, evaluated on the full native graph: open executable issue, admissible grouping ancestors, satisfied native blockers on the unit and ancestors, and relevant validity conditions. A native blocker outside T still has its actual GitHub state.

For a scope S, return the first element of P restricted to E intersect S, or report no eligible work. The account scope includes all leaves; repository scope R retains exactly those leaves owned by R; subtree scope retains the leaves under the selected native issue. All use the same selector. In particular, repository filtering must not remove an inherited foreign ancestor blocker before readiness is computed.

**Order invariant:** the repository-ready sequence is the global-ready sequence restricted to that repository. This follows immediately from the definition of restriction: filtering a sequence preserves relative order, and filtering by readiness and repository commutes. If global next selects issue i owned by R, repository next R selects i on the same valid read state: any earlier eligible R issue would also precede i globally, a contradiction.

Closing a work unit changes its eligibility, not its ordering position. Reopening, inserting, moving or reprioritizing an issue affects both views from the same native state. There is no destructive pop, duplicated completion state, exclusive work claim or new worker manager. Priority alone is never a dependency.

## Manual ordering and architecture

Use the existing native `itree move`, `attach`, `detach`, and guided `new` operations, generalized to cross-repository nodes of the account tree. A maintainer orders siblings and moves issues or grouping subtrees in the one tree. Its preorder is the global linear order; each repository's linear order is the restriction of that preorder. A grouping's descendants move together when the grouping is moved.

Repository-local commands also edit that same native tree. When a projected parent or sibling relationship skips foreign ancestors, it is not a native relationship for mutation purposes: resolve the intended concrete native parent and sibling position, and ask for explicit placement when ambiguous. Never create a second local sibling order. Cross-repository moves do not transfer an issue to a different repository or implicitly modify unrelated blockers or release metadata.

The implementation is the existing CLI, scope/root resolution, one tree loader/traversal/readiness/validation core, and the existing GitHub adapter. Generalize graph identity and retrieval to follow native edges across repositories; preserve native sibling order and complete pagination. Both global and local views use the same graph and selector. Do not report DONE from an incomplete or unreadable graph.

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

Respect the native GitHub [sub-issue API](https://docs.github.com/en/rest/issues/sub-issues), [issue-dependency API](https://docs.github.com/en/rest/issues/issue-dependencies), and [hierarchy limits](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/adding-sub-issues). Preflight the actual required cross-repository relationships, public/private visibility and permissions, direct-child limits and nesting depth before adoption or moves. If a required relationship is not representable, report the concrete constraint; do not silently omit work or introduce a shadow order. Preserve the existing mutation recovery contract: reread live state after an ambiguous or partial write.

Native milestones remain repository-scoped release metadata. Generalize the existing milestone/backlog direct-root rules so that release groupings are valid within the account tree without inventing a separate priority hierarchy. Do not allow a move to assign a native milestone belonging to a different repository. Preserve existing release contracts and distinguish an explicit release reassignment from a priority edit.

## User scenarios and acceptance

### US1. One manually ordered global tree (NS-001)

Create the example tree using actual native cross-repository parentage. With all leaves open and ready, global next returns A#11. Close it through the existing work-unit contract; global next returns B#21, then A#12 after B#21 closes, then B#22, then A#13. Confirm repository views are exactly the restrictions shown above, including disjoint branches and projected ancestry. A second client with no local state sees the same order. Verify qualified JSON output.

### US2. Manual ordering from either scope (NS-001)

Reprioritize B#21 relative to its native siblings. Both the global view and B's view reflect the new native state; neither uses a second write. Reorder A's work through the repository-scoped command using an actual native placement, and verify the global order reflects it. Move a grouping as a block. Test a projected sibling pair that is not a native sibling pair: no ambiguous or invalid mutation occurs. Verify no issue transfer, unintended dependency/milestone write, or stored local/global rank is needed. Insert an ordinary new issue and observe it in both views without another membership or order write.

### US3. Readiness in the full tree (NS-001)

Put a blocked foreign leaf before a ready leaf. Verify selection skips it until its blocker closes. Block a grouping in repository A containing descendants owned by B; B's filtered view must not permit work hidden by the omitted ancestor. Test a blocker outside the account tree, reopening a unit, and a foreign grouping with no executable local descendants. Every repository-ready order must equal the corresponding restriction of the global-ready order.

### US4. Adopt existing trees (NS-001, NS-002)

Attach repository roots beneath the account ledger in an explicitly chosen order. Verify all original native internal relationships, sibling positions, issue contents, state, milestones and blockers. Compare repository projections before and after attachment. Then move a work unit into another repository's grouping; observe its new account position and its correct owning-repository projection. Verify work and close operate on the original owning issue. A new managed issue filed normally is visible without further enrollment metadata.

### US5. Validation and failure behavior (NS-001, NS-003)

Generalize `doctor` and `scan` for the account: ambiguous roots, unreachable managed open issues, duplicate/cyclic ancestry, hidden open descendants, dependency inconsistencies, unreadable required edges, actual native limits and invalid placement. Distinguish unmanaged repositories, not-yet-enrolled trees and incomplete reads from a genuinely exhausted account tree. Exercise identical issue numbers in different repositories, nested foreign groupings and paginated relationships. Verify actual GitHub mutations and existing error recovery, not just exit status. No malformed or inaccessible higher-priority branch may silently disappear.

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

This is the durable product specification. The [contribution workflow](../../CONTRIBUTING.md) places active delivery plans, tasks and evidence on actual owning work-unit issues. Update the current [constitution](../../.specify/memory/constitution.md) and [organization model](../../src/itree/WORKFLOWS.md) as part of implementation; this specification does not claim that the currently shipped repository-scoped loader already implements the model. No live account migration or runtime implementation is claimed here.
