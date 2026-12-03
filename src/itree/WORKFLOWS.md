# itree organization model

`itree` maintains one deterministic GitHub issue tree per repository and tells an agent the single next thing to do.
This file is the doctrine source; it ships as package data and `itree help model` prints it verbatim.

## Ontology (one screen)

```
root ledger        The single parentless issue anchoring the repo's work tree.
                   Titled `Ledger: ...`. A grouping issue, never a work unit.

grouping issue     A ledger, milestone, backlog, roadmap, or phase issue.
(milestone ledger) Orders work units. Not itself a unit of work.

milestone ledger   A `Milestone: TITLE` grouping issue that is a DIRECT CHILD
                   of the root ledger. Its descendants are release-scoped and
                   carry native GitHub milestone TITLE.

backlog ledger     A sibling DIRECT CHILD branch of the root ledger. Its
                   descendants are unscoped and have no native GitHub milestone.

work unit          A significant coherent implementation/proof boundary.
                   A counted leaf is a candidate, not proof of a warranted PR.
                   ALWAYS A LEAF. Acceptance criteria, proof obligations,
                   implementation checklists, and status all live in its
                   body or comments -- never in child issues.

sub-issue          A GitHub issue attached as a child of another. Legal only
                   under a grouping issue, only for a separate PR-sized unit.

preorder           Depth-first, left-to-right walk of the tree.
next               First ready open work-unit issue in preorder that no
                   pending closing PR covers. The one next task.
```

## Repo state machine

`itree doctor OWNER/REPO` classifies the repo.
Route by state:

```
STATE             DETECTED BY                        ACTION
---------------   --------------------------------   ------------------------
NO_TREE           no root ledger (E001)              itree init OWNER/REPO "Ledger: ..."
FOREST            open issues unreachable from root  itree triage OWNER/REPO
                  (E010/E011)
ERROR             E-findings                          dispatch issue-itree-maintenance synchronously;
                                                      wait for its evidence before dependent work
WARNING           W-findings                          dispatch issue-itree-maintenance asynchronously;
                                                      continue substantive work
CLEAN_WITH_WORK   no E/W finding, open work unit      itree next OWNER/REPO  ->  work  ->  itree close
DONE              no E/W finding, no work units       stop, or itree new for genuinely new work
```

Severity controls maintenance timing, not whether work is possible.
An error requires a synchronous maintenance handoff before *dependent* work continues; a warning lets substantive work continue while maintenance runs asynchronously.
The maintenance agent is always the escape hatch.
It rereads live state, appends its remediation ledger entry as a comment on the root ledger issue, repairs or routes the issue, and returns an evidence-backed disposition without substituting tree repair for substantive work.

## The four rails

Each rail is a refusal that keeps agents from the four ways issue trees rot.

### Rail 1 -- File, don't invent (`new`)

`new` without a placement creates nothing.
It shows where the work already fits.

```
$ itree new owner/repo "Cache the preview render"
Nothing was created. Fit the new item into existing work FIRST.

Open work units (2):
  #3 Editor preview sync
  #4 Export command proof

Grouping issues:
  #2 Milestone: v1

Less than one PR of work -> absorb it into a work unit:
  itree absorb --into owner/repo#3 --title "Cache the preview render" --body "..."
A full PR-sized unit (independently valuable, reviewable, own
acceptance criteria) -> create it under a grouping issue:
  itree new owner/repo "Cache the preview render" --under owner/repo#2 --body "..."
```

### Rail 2 -- Work units are leaves (`new --under` a work unit)

You cannot decompose a work unit into child issues.
Sub-tasks are body content.

```
$ itree new owner/repo "Wire change events" --under owner/repo#3
Refusing: #3 "Editor preview sync" is a work unit, and work units are leaves.
Implementation tasks belong in the work-unit issue body or comments.
If this item is part of that work unit, absorb it instead:
  itree absorb --into owner/repo#3 --title "Wire change events" --body "..."
```

### Rail 3 -- Absorb, don't fragment (`absorb`)

Sub-PR content merges into a work unit verbatim -- nothing summarized, nothing lost.
A source issue is cross-linked, detached, and closed as duplicate.

```
$ itree absorb owner/repo#31 --into owner/repo#14
Absorbed owner/repo#31 -> owner/repo#14
Next: itree doctor owner/repo
```

### Rail 4 -- Traverse, don't re-plan (`next` -> work -> `close`)

`next` names one unit and the standing instruction.
Do it, close it, ask again.

```
$ itree next owner/repo
Next work unit:
  #3 Editor preview sync

Instruction:
  Work from issue #3; keep planning state on that issue.
  Open the PR when implementation starts; synthesize its body from the issue.
  Keep implementation tasks in the issue body or issue comments.

$ itree close owner/repo#3 --reason completed
owner/repo#3
```

## Milestone orchestration

A release has two owners: a native GitHub Milestone owns release grouping, while its `Milestone: TITLE` grouping issue owns traversal order.
Create both through one command:

```
$ itree milestone owner/repo "v1" \
    --under owner/repo#1 \
    --issues owner/repo#8 owner/repo#13
owner/repo#21 milestone=4
```

Placement is mandatory.
Without `--under`, the command creates nothing, lists existing milestone ledgers and the root-ledger target, prints an exact command with placement, and exits nonzero.

With placement supplied, the command fetches the full tree and all open or closed GitHub Milestones before writing.
It accepts only the unique reachable root ledger as `--under`. A generated `Milestone: TITLE` ledger is its direct child; Backlog is a sibling branch, not a valid parent.
It rejects every other parent before any GitHub mutation, along with malformed tree state, a `Milestone: TITLE` collision, and duplicate or invalid work-unit leaves.
When a native GitHub Milestone with exactly that title already exists and no `Milestone: TITLE` issue does (the `W041` state), the command adopts it instead of creating a second one, and the `W041` repair route names that invocation.
A successful preflight fixes this effect order:

1. Create the GitHub Milestone, skipped when adopting an existing one.
2. Create `Milestone: TITLE`, attach it beneath `PARENT`, and assign the milestone.
3. In CLI order, attach each parentless supplied work unit or replace the parent of each parented unit, then assign the milestone.

GitHub has no cross-resource transaction for these operations.
After mutation starts, `itree` stops at the first explicit rejection or indeterminate timeout, interruption, or unusable response.
It does not roll back, compensate, retry, silently reuse an object, or attempt the remaining suffix.
The error identifies the confirmed prefix, current outcome, untouched suffix, and each work unit's preflight-recorded parent, sibling position, and milestone assignment.
Recovery always begins with a live GitHub and tree reread.

## Diagnostic maintenance

Every error and warning in `itree doctor` protects an explicit ideal tree model, reports the observed deviation, and supplies a repair route.
Use `itree doctor OWNER/REPO --explain CODE` for that policy and dispatch the shipped `issue-itree-maintenance` prompt.
The root ledger issue holds an append-only maintenance ledger: add one `## itree maintenance ledger` comment for each handled finding with the code, affected live objects, ideal model, selected repair, dispatch timing, before/after evidence, disposition, and substantive work unit that remains in progress.

## Proportionality doctrine

The tree records significant work-unit decisions, not task lists.
Consult the canonical packaged doctrine with `itree help pr-scoping`.
Keep it proportional:

- A coherent root-cause cluster is one review/proof boundary when it warrants a PR.
  Small urgent repairs may go directly to main under owner authorization; organization, verification, reconciliation, and review residue do not automatically warrant separate PRs.
  Absorb related symptoms and proof tasks into the owning unit (Rail 3).
  The structural count is advisory, not a semantic classification or a pending-PR count.
- If it is genuinely a separate, independently reviewable PR, it is a new work unit under a grouping issue (Rail 1), never a child of another work unit.
- `itree doctor` emits advisory `Q…` structure questions (e.g. a tree that is large relative to the codebase, or a unit with no acceptance criteria).
  They are prompts to reconsider proportion; they never change exit status.

The tree should be as small as the work is.
When in doubt, absorb.

## Deferred groupings (long-horizon shelves)

A milestone or backlog ledger may legitimately hold no work units yet, on purpose: far-future capabilities are often best left un-broken-down until prerequisite work lands, so premature breakdown does not churn.

Label such a grouping `deferred` (configurable via `deferral_label` in `~/.config/itree/config.toml`). `itree doctor` then reports it as informational `I010` ("deferred, awaiting breakdown") instead of warning `W030` (dead shelf).
An untagged empty grouping still warns as a stale shelf.
Because a deferred grouping has no open work units, `next` skips past it until its work is filed in.

## Routed groupings (work owned by another repository)

A milestone or backlog ledger may keep its place in this tree for cross-repository ordering after its work units move to the repository that owns the code.
Record the hand-off with a coordination routes contract in the grouping's body, naming the owner issue in the other repository:

```itree-contract
kind = "coordination"
evidence = "routes"
owner = "OWNER/OTHER-REPO#N"
role = "grouping"
```

`itree doctor` then reports the grouping under `I011` ("routes its work to OWNER/OTHER-REPO#N") when its owner is live, and under `W031` when it is not, instead of warning `W030`.
Only a well-formed fence whose `owner` is a qualified ref to another repository counts; a same-repository owner still warns `W030`, and a malformed fence is `E018` and still warns `W030`.
Doctor reads each distinct routed owner once, with one repository-graph read of the owner issue and its sub-tree.
A closed owner, an owner whose tree has no open work unit, or an owner that cannot be read (no access, deleted, or transferred) produces warning `W031` (`dead_routed_owner`) instead of `I011`.
An open owner with open work keeps the informational `I011`.
`itree doctor --explain W031` gives the repair routes.
Because a routed grouping has no open local work units, `next` skips past it.

## Foreign sub-issues and blockers

GitHub allows a sub-issue or native blocker from another repository, and `gh issue transfer` leaves a transferred issue listed under its old parent.
Each repository owns one tree, so `itree` keys every edge by repository and number and keeps a foreign issue out of the local tree.
`itree doctor` names each foreign edge with its repository as informational `I012`; `itree tree` shows a foreign sub-issue as a qualified `[foreign]` leaf under its local parent.

A foreign sub-issue is not a live local descendant: a grouping whose only children are foreign still warns `W030`.
Detach a child that a transfer left behind.
When the grouping deliberately hands its work to the other repository, record the route with a coordination contract on the grouping (see Routed groupings).
An open foreign blocker gates local readiness; a closed foreign blocker does not.
`itree next` skips a work unit blocked only by an open foreign issue, and `itree tree` names the blocker as `OWNER/REPO#N` in its `[blocked by ...]` annotation.
Blocker state arrives with the graph query, and the >100-blocker REST fallback carries the same state field.

## Work units waiting for review

`itree next` passes over a ready work unit that a pending closing PR covers: an open, non-draft PR to the default branch, which GitHub reports as `MERGEABLE`, and which closes the unit by GitHub's closing link or by a closing keyword in its body (`Closes #N`).
The body keyword counts on its own, because GitHub records no closing link for a PR that `GITHUB_TOKEN` opens.
When the PR becomes a draft, conflicts, or closes without merge, `next` names the unit again.
`itree tree` and `itree doctor` do not read PRs.

## Redo risk between small and large units

A large work unit (`size:l` or `size:xl`) usually rewrites the surface it touches.
`complexity:*` is drift risk, not scope, so it does not make a unit large.
A smaller unit on that surface is wasted if `next` hands it out first.
Labels do not decide this order: the risk is a relation between two issues, so record it on the pair.

```
RELATION                                        RECORD                          EFFECT ON next
large unit contains the small unit's work       itree absorb SMALL --into LARGE small unit leaves the queue
large unit makes the small unit obsolete        superseded label, close         small unit leaves the queue
small unit builds on what the large unit changes SMALL blocked by LARGE         small unit waits
large unit consumes what the small unit produces LARGE blocked by SMALL         small unit goes first
unrelated                                       redo_risk record (below)        sibling order decides
```

`itree doctor` asks advisory `Q006` when a unit names the same file path as a large unit, `next` can select it before the large unit closes, and no blocker chain links the two.
A file path named in both bodies is the evidence; a shared topic is not.

When the two units only share a file, record that judgment in the body of either issue, usually the large unit, where an agent reads it before it starts:

```itree-contract
kind = "redo_risk"
evidence = "records"
independent_of = ["#47", "#48"]
files = ["categories/lattices.py"]
```

`independent_of` names the other issue of each judged pair, so the record names both issues. `files` names the shared paths that were judged, in the same full or root-relative form a body uses.
Q006 leaves a recorded pair out while every file the two bodies share is among the recorded `files`.
When an edit makes the pair share another file, the pair returns, because the judgment did not cover that file.
A record without `independent_of` or `files`, or with another `evidence` value, is `E018` and removes nothing.

## Completion contracts

GitHub parentage owns tree shape, native blockers own readiness, and issue bodies own the work contract.
Use an `itree-contract` fence only when those native surfaces cannot express a semantic obligation transfer, proof boundary, or revalidation trigger.

```itree-contract
kind = "implementation"
evidence = "routes"
owner = "#42"
requires = ["#7"]
revalidate_on = ["#84"]
completion = "completed"
```

The fence is strict TOML. Valid `kind` values are `implementation`, `proof`, `research`, `audit`, `coordination`, and `redo_risk` (see Redo risk between small and large units). Valid `evidence` values are `routes`, `records`, `narrows`, and `discharges`. Refs use `#N` for the same repo or `OWNER/REPO#N` for a qualified issue.

The audit reads each top-level `itree-contract` fence in the body of every issue, open or closed, as a declaration by that issue. It reads closed issues because it checks closure claims. To quote an example without declaring a contract, put the example inside a longer outer fence, such as four backticks with the info string `markdown`, or label the example fence `toml`. The audit does not read a contract fence inside a longer outer fence. It still reads a top-level `itree-contract` fence after the example.

Use the fields as a small semantic contract:

- `owner` names the current downstream owner of a routed obligation.
- `origin` names the original obligation when later evidence claims to discharge it.
- `requires` names grouping or work-unit refs that must produce executable descendants or implementation evidence.
- `revalidate_on` names later owners, case families, subtypes, or capabilities that can invalidate a closed claim.
- `role` may declare `grouping` or `work_unit` when the issue body needs to make the intended role explicit.
- `decomposition` may declare `partial` or `complete` for grouping decomposition claims.
- `completion = "completed"` marks an explicit closure claim even when the GitHub issue is still open.

Malformed fences are `E018`. A closed or completed implementation route remains `E016` until the terminal owner provides matching implementation discharge evidence for the same `origin`. Audit, research, planning, and coordination records cannot discharge implementation.

Completion contracts do not create a second scheduler.
`next` still uses native blockers for readiness and preorder as the deterministic tie-breaker among ready work units.
