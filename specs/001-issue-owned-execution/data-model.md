# Issue-owned execution data model

The GitHub issue is the unit of recovery. Its body holds current state. Its comments
hold decisions and evidence that must remain readable when the current state changes.
Temporary files used by upstream scripts represent one read of that issue.

| Record | Identity and contents | Rules |
| --- | --- | --- |
| Work unit | GitHub issue node ID and qualified issue reference. Record the current repository and number when resolving the reference. | Reuse itree's issue identity and existing work-unit classification. Resolve a transfer before writing. The caller must see which issue received the change. |
| Original contract | Exact objective and acceptance text, delimited separately from generated sections. Record the source, accepted clarifications or amendments, and the version examined. | Preserve original bytes when editing another section. Record authorized amendments explicitly. A generated requirement cannot narrow the original. Reject malformed, duplicate or ambiguous section boundaries before writing. |
| Current work | Requirements with stable issue-local IDs, clarifications, north-star contributions, plan, ordered tasks and review checklists. | A task has a stable ID, status, prerequisite IDs, requirement references, evidence references and a concrete contribution to a goal. Preserve IDs when reordering. Reviewers own checklist verdicts. |
| Stage result | Current issue sections and linked evidence or hook outcomes. | The agent publishes and verifies results before advancing. A later revision preserves evidence and outstanding obligations. |
| Review | Reviewer, issue, exact contract text examined, contract digest, full code commit ID with repository, evidence per condition, goal contribution and disposition. | Store the reviewed text in a retrievable issue comment or linked evidence comments and identify them by ID. Hash the exact UTF-8 bytes with SHA-256. A later review can retrieve the recorded bytes and check the digest even after a body edit. A missing or edited evidence record that cannot be verified invalidates that evidence. |

## Body and file mapping

Recognize the issue sections by explicit start and end delimiters outside code fences.
The publishing agent preserves other sections and user-authored text. On intake, the existing objective is preserved when sections are
first added. The original contract remains an independent input to analysis and review.

| Working copy | Owning issue data |
| --- | --- |
| `spec.md` | Current requirements and acceptance scenarios. Resolved clarifications also cite their decision comments. |
| `plan.md` | Current implementation plan and links to design decisions. |
| `tasks.md` | Ordered task records, dependencies and evidence. A stable task reference pairs its owning issue with the local task ID. |
| `research.md`, `data-model.md`, `contracts/`, `quickstart.md` | Issue-specific research and design detail in linked comments. The issue body indexes the current result. |
| `checklists/` | Reviewer-owned requirements checks on the issue. A checklist result and an implementation task have different meanings. |

## Readiness and transitions

- For a task to be ready it must be unfinished and every named prerequisite must be
  complete. Choose the first ready task in the issue's declared order. Missing,
  external, duplicate or cyclic IDs must produce a diagnostic naming the affected
  tasks. An empty ready set cannot establish acceptance of the issue.
- A stage reads the live issue. A failed mandatory hook stops its dependent step.
  The agent publishes the result using GitHub, reads back the result, and leaves
  the stage incomplete when publication fails. A subagent reconciles competing
  changes, including the effects of revised requirements on prior evidence.
- Analysis with missing coverage returns to planning. Convergence or review with an
  unmet condition returns to implementation. Reuse the open task for the same
  obligation. A substantive amendment invalidates decisions that depended on the old
  contract. An earlier decision remains available with the version it examined.
- On resume, read the current contract, plan, tasks and evidence from the live issue.
  Continue the applicable upstream stage. Local scratch does not establish completion.

[Work-package layout](https://github.com/dzackgarza/itree/issues/65) · [Stage integration](https://github.com/dzackgarza/itree/issues/69) · [Task readiness](https://github.com/dzackgarza/itree/issues/67) · [Recovery](https://github.com/dzackgarza/itree/issues/74)
