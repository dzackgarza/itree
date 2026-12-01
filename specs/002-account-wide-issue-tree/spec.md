# Feature specification: Account-wide ordered merge of repository issue trees

**Status:** Proposed product contract (2026-12-01). Supersedes the earlier account-root/reparenting proposal in this file. The maintainer requires manual global linear ordering, preservation of the existing native ordered tree within each repository, and no manual synchronization of two copies of an order.

**Objective (NS-001):** Select the next substantive work unit and its actual owning repository from the entire fleet. Preserve NS-002 and NS-003: existing issues own their work packages, evidence, and closure contracts. The scope is ordering work, not managing workers.

## Architecture

Keep every existing repository root ledger, native sub-issue tree, sibling order, native blocker, milestone, issue, and issue-owned Spec Kit work package. Do not attach repository roots or their issues to an account-wide parent. That would require moving nodes out of repository trees to interleave their work.

The account has an ordered agenda of **repository queue segments**. It records only inter-repository priority decisions. Store it in one GitHub issue body, identified by an explicit qualified account-agenda reference or an unambiguous native marker. This issue is not a new parent of the repository trees, does not duplicate their issue inventory, and does not own their implementation. No GitHub Project, external service, mirrored issue hierarchy, per-issue global ranks, copied dependencies, persisted expanded queue, or reconciliation daemon.

A repository's existing root identifies a scheduling stream. Usually that stream contains issues owned by that repository. Where an existing native foreign sub-issue belongs to another repository, its stream is determined by its native ancestry, not by copying it into both streams. Use stable GitHub identity for deduplication and actual qualified owner/repository/number for execution. Preserve existing local selection semantics; ensure a foreign grouping is not mistaken for an executable work unit, and check the actual leaf and ancestor blockers across repository boundaries. A malformed or ambiguous native tree is a diagnostic, not an invitation to silently drop work.

### Domain model and exact semantics

For each managed repository root r, let P_r be the structural preorder sequence of work-unit leaves of its existing tree, before readiness or open/closed filtering. The leaves must have unique identities across streams. Structural traversals include retained closed work units: closure is a readiness change, not deletion of an ordering position.

An agenda entry is (r, c), where c is one of:

- **through issue/grouping**: a qualified native issue reference in r's tree, denoting the cut immediately after its subtree in preorder (after the leaf itself for a work unit; a grouping with no current leaves still denotes its exit position);
- **rest**: the cut after the entire tree.

An agenda is an ordered list of these entries, not a list of all issues. Consecutive entries for the same root can be compressed. The initial default is a deterministic tail of the remaining streams discovered by the existing owned-repository scan, excluding unmanaged repositories and inaccessible results that cannot be classified. Explicit remainder entries allow the maintainer to prioritize a whole stream. The implicit tail covers any remaining work in every discovered managed stream in a documented stable root order; that fallback is not an inference of substantive priority. No separate membership registry needs to be maintained.

Example (short repository names are illustrative; persist qualified references):

```yaml
- repo: owner/A
  through: owner/A#11
- repo: owner/B
  through: owner/B#22
- repo: owner/A
  through: owner/A#12
- repo: owner/B
- repo: owner/A
```

Here A has native leaf order a1=#11, a2=#12, a3=#13; B has b1=#21, b2=#22, b3=#23. The derived order is a1, b1, b2, a2, b3, a3. If entire repositories are to be prioritized, use only remainder entries. Fine-grained switching points are optional.

Algorithm: set a cursor to the beginning of each structural stream. For each agenda entry, resolve its current cut in the corresponding stream; emit the as-yet-unemitted prefix through the cut, advancing the cursor monotonically. If the cut is at or before the cursor, emit nothing. After the explicit entries, emit each remaining stream suffix in the deterministic tail order. Never persist the expanded sequence. A grouping cut uses the native traversal exit boundary even when it has no leaves.

For a fixed valid read snapshot, this algorithm defines a unique sequence G.

**Preservation theorem:** restricting G to stream r yields P_r exactly. Proof: the cursor for r advances only forward; each emitted segment is the next contiguous interval of P_r, and the remainder emits all unconsumed elements. Consequently every leaf is emitted once and in its original order. Distinct streams are disjoint by native issue identity.

**Expressiveness theorem:** every global interleaving that preserves all the P_r can be expressed as an agenda. Proof: decompose the desired interleaving into maximal consecutive runs belonging to the same stream. Each run consists of the next contiguous interval of that stream, because the interleaving preserves its order. Encode that run by a cut through its final leaf, or by rest if it ends the stream. Applying the algorithm recovers the interleaving run by run.

Thus arbitrary compatible global ordering is possible without copying repository order. A global permutation reversing two leaves of one repository is not compatible with preserving that repository's order. Additional inter-repository information is unavoidable: even two single-leaf streams admit two global orders with identical local metadata. The agenda stores that missing information alone. It is not a second authority on local ordering.

### Readiness and the next unit

Construct structural G first; then filter it by the existing eligibility contract, including open issue state, admissible grouping ancestors, native blockers (including blockers outside the fleet), and the existing relevant validity conditions. The resulting sequence is the derived ready queue Q. Global next returns its first element with its actual owning repository and qualified issue identity.

Evaluate readiness in the complete native context, not a separately stored flag. A blocked leaf or group is skipped according to existing local readiness semantics; it does not block unrelated later work. Ordering is not dependency. Do not turn cross-repository priority choices into native blockers.

For any stream r, restricting Q to r yields the same eligible sequence as local itree selection on the same state. Proof: filtering commutes with restriction to r, and the preservation theorem gives G restricted to r = P_r. In particular, if global next returns a unit from r, that unit is local next for r. If another eligible unit preceded it in the local sequence, it would precede it globally, contradicting global selection.

`next` is read-only. Do not consume an agenda entry when it is selected or closed. A closed leaf remains at its structural position, and reopening restores its eligibility at that position. No global write is needed on issue closure. A concurrent read is not an exclusive claim; worker dispatch/claiming is not introduced here.

### Local edits and global edits

1. Repository-local placement, sibling reorder, reparent, absorb, and close retain their native mechanisms, subject to the existing invariants. No agenda rewrite is needed for ordinary insertion, reordering, or lifecycle changes. Re-expand against current tree state on each read.
2. Cross-repository priority edits change agenda entries, not local parentage, local sibling positions, blockers, or milestones. Provide explicit segment placement/reorder. An expanded global list is a computed view; it may be used to choose a desired compatible interleaving, then compile the edit into the corresponding run boundaries. Do not persist the expanded list.
3. A global edit reversing same-stream order must be rejected with the relevant local order and ordinary itree move route. The user can first perform the intended native local structural change, then optionally adjust cross-stream interleaving. Never silently rewrite the local tree from a global list.
4. Cuts are identity-anchored rather than copied ranks. Inserting a1.5 before a2 places it in the segment ending at a2; moving a local subtree can change which work precedes a cut. If a later cut is now behind the cursor, it is empty. These are specified effects of local order changes, not synchronization faults. A cutoff is a semantic instruction to schedule through a location in the live tree, not a frozen promise about all current leaves.
5. Retain valid anchors even if closed. If an explicitly referenced cut is removed from its tree, deleted, transferred outside its stream, or inaccessible, do not guess a replacement boundary or report the fleet exhausted. Report the precise invalid/unreadable reference and allow an explicit agenda edit to remove or replace that now-undefined cross-repository priority decision. Do not require a manual agenda edit for ordinary closure, insertion, or in-tree reordering. Distinguish genuine anchor removal from failed reads.

A material distinction: there are two kinds of priority information, not two mechanisms representing the same order. Local precedence is stored once in native sibling order. Global interleaving decisions are stored once in the agenda. The total global order is computed, never maintained as a third copy.

### Integration and interface

CLI -> account/root resolution and agenda loader -> existing repository tree loader(s) -> ordered merge -> existing readiness selector and diagnostics. Local commands remain independent of global agenda availability; global commands must not silently treat a failed tree or blocker fetch as an empty repository. Reuse existing graph loading, pagination, identity resolution, and readiness logic rather than add a second scheduler.

Proposed command shape (exact naming to be fixed in planning):

```sh
itree next OWNER                 # global next
itree tree OWNER                 # derived global order and segment boundaries
itree doctor OWNER               # existing per-tree diagnostics + agenda validity
itree next OWNER/REPO            # unchanged native local next
itree move OWNER/REPO#N --under OWNER/REPO#P --before OWNER/REPO#S
# Account agenda edits change the ordered segments only.
```

Use explicit account scope (OWNER) versus repo scope (OWNER/REPO). Display and JSON include the actual executable issue's qualified reference, repository, and scheduling stream if different. Existing `work`, `close`, `next --within`, milestones, labels, guided filing, and issue-owned planning remain unchanged. Label classifications may inform a human's priority decision; they are not another rank. Do not require one account parent or relax repository-local milestone structure.

No tree migration is necessary: bootstrap by discovering existing managed roots and defining their interleaving. Preserve any current foreign relationships and detect duplicate/malformed reachability. No native GitHub parentage/depth limits are added by the agenda. Use the live authenticated API for normal local mutations. Account reads over multiple repositories are not an atomic GitHub transaction: the mathematical contract is for a fixed successfully read state, and mutation commands must preflight and verify their actual target. An incomplete read cannot prove the global next item if it might hide earlier eligible work. Use existing conflict-preservation rules for editing the single agenda body; no manual reconciliation of local and global copies.

## User scenarios and acceptance

### US1. Manual global and local ordering (NS-001)

Set up A and B with at least three native leaves each and groupings of their own. Use the example agenda to obtain a1,b1,b2,a2,b3,a3. Change the account order to b1,a1,b2,a2,a3,b3 using segment edits. Verify both local native trees, sibling orders, and parents are unchanged. Read the agenda and derived order from a fresh client with no local state. Verify global next and local next for its selected stream agree. Check that a proposed cross-stream edit reversing a1,a2 is rejected without a write; then reorder A through the ordinary native command, and verify global traversal reflects the new A order. Compare every eligible stream projection with its local order, not just the first item.

### US2. Dynamic work without synchronization (NS-001, NS-002)

Starting with the example agenda, insert a4 between a1 and a2 in the native A tree. The global sequence becomes a1,b1,b2,a4,a2,b3,a3 with the exact same agenda body. Close a1; next is b1, not a4. Reopen a1; it returns at its structural position. Move a4 within its native tree and verify the recomputed segment membership. Move a cutoff behind an earlier cut; verify the now-empty segment does not duplicate work. Test a cutoff at an empty grouping that later receives a leaf. File ordinary new work in an explicit rest stream and a newly discovered managed stream; verify it is covered without copying issue inventory or ranks. Verify no agenda writes occur for these normal lifecycle and local-order changes.

### US3. Dependencies across scopes (NS-001)

Block a1 on a native issue in another repository, then block a grouping containing b1,b2 on an issue outside the agenda's explicit entries. Compare global next and every local next with the existing readiness contract. Close and reopen the blockers, and verify the next result follows the live states without an agenda change. Test an existing native foreign work unit with a blocker in its own repository: select it at its actual scheduling position and return its actual owning repository, without duplicating it in another stream or bypassing the blocker. A priority edit must not change the blocker graph.

### US4. Preservation of existing trees and work packages (NS-002, NS-003)

Enroll existing repositories without reparenting any issue. Compare before/after issue identities, root and grouping parentage, all sibling positions, blockers, native milestone assignments, issue bodies, and open work. Demonstrate a global interleaving crossing repository boundaries and a grouping cut. Run the existing work/close loop on the selected qualified issue and verify the original issue remains the work-package owner. Local next and issue-local next --within retain their contracts. No duplicate work-unit issue, new global tree parent, copied acceptance contract, or synchronized priority field is created.

### US5. Failure behavior and completeness (NS-001, NS-003)

Exercise an invalid agenda syntax, missing or ambiguous account agenda, an anchor removed from its stream, unreadable graph, paginated child/blocker data, colliding issue numbers across repos, and duplicate/cyclic native ancestry. Distinguish managed, unmanaged, inaccessible, blocked, and exhausted cases. Report unresolved reads rather than claiming no work. Verify a rejected global edit writes no local tree data. Verify conflicting concurrent agenda edits preserve confirmed edits or report conflict according to existing issue-owned write rules. Check any mutation through its observed GitHub state, not just exit status.

## Functional requirements

| ID | Requirement | Acceptance |
| --- | --- | --- |
| FR-001 | Preserve all existing repository-native ordered trees. Record only inter-stream cuts/remainder positions in a single GitHub agenda. Do not globalize native parentage or replicate local ordering or dependency data. | US1, US4 |
| FR-002 | Derive global order by monotone prefix merge with complete remainder coverage. Preserve each stream projection exactly and express every compatible interleaving. | US1, US2 |
| FR-003 | Provide manual global segment ordering; existing local tree edits remain native. Reject incompatible local-order reversals without silent reparenting or rank overrides. | US1 |
| FR-004 | Construct structural order before filtering eligibility. Apply existing leaf and ancestor readiness and native cross-repository blockers. Global next agrees with local next of the selected stream for the same valid state. | US2, US3 |
| FR-005 | Recompute after ordinary native edits, closure/reopen, and new work without an agenda synchronization write. Resolve cutoff identity and diagnose actual anchor removal or unreadability. | US2, US5 |
| FR-006 | Scope account and repository CLI correctly; return actual work ownership; reuse existing diagnostics, completeness/failure semantics and existing issue-owned execution. | US3–US5 |
| FR-007 | Preserve milestone, label, blocker, issue-body and Spec Kit contracts. Update the organization model, help and NS-001/Principle I clarification to distinguish native local order from derived account merge, without deleting the repository-tree invariant. | US4 |

## Success criteria

- SC-001: Native repository trees remain unchanged after account enrollment and global reprioritization; the global ready order restricts to each native local ready order.
- SC-002: The example and a second arbitrary compatible interleaving are produced from the agenda; local and global edits exhibit the precise effects in US1–US2, including closure without advancing a cutoff.
- SC-003: Native dependency changes, work intake and completion are observed from a fresh client without extra priority, dependency or membership synchronization writes.
- SC-004: All five scenarios pass at the public command boundary, including native GitHub read-back for real mutations. No inaccessible or malformed input is silently treated as completed work.
- SC-005: Only the cross-repository interleaving decisions are additional persistent order information. There is no mirrored order, copied graph, external app, synchronization service, or destructive dequeue/claim mechanism.

## Spec Kit delivery ownership

This is the durable product specification, analogous to [001-issue-owned-execution](../001-issue-owned-execution/spec.md). Active delivery plans, tasks and evidence belong to the actual owning work-unit issue(s) under [CONTRIBUTING.md](../../CONTRIBUTING.md). The agenda is not a work-unit backlog or a Spec Kit plan: it orders the existing work streams only. No live migration or implementation is claimed. The cutoff representation and exact CLI spelling are design proposals; their required observable semantics above must not be weakened during planning.
