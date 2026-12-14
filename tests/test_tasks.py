from __future__ import annotations

import json

import pytest

from itree.models import (
    DocumentedTestEvidence,
    PendingEvidence,
    QualifiedTaskRef,
    ResolvedEvidence,
)
from itree.tasks import TaskDocument, TaskWireFailure, parse_task_document

TASKS = """<!-- itree-task-document:v1:start -->
- [x] T001 id = "T001"
    order = 0
    prerequisites = []
    requirements = ["R71-10"]
    evidence = {"resolved":[{"kind":"documented_test","command":"uv run --locked pytest tests/test_tasks.py","report":{"repository":"dzackgarza/itree","issue_number":71,"attempt_id":"A-T015","report_id":"v1-box-and-fields"}}]}
    goals = [{"id":"NS-002","rationale":"preserve a completed task for handoff"}]
    description = "Create v1 tasks in src/itree/tasks.py"
    acceptance = "Its checkbox and fields persist."
- [ ] T003 id = "T003"
    order = 1
    prerequisites = ["T001", "OWNER/B-REPO#2:T001"]
    requirements = ["R71-10", "R71-03"]
    evidence = {"pending":"record the task acceptance evidence"}
    goals = [{"id":"NS-002","rationale":"preserve the task for a new session"}]
    description = "Read task prerequisites in src/itree/tasks.py"
    acceptance = "The prerequisite identities are preserved."
<!-- itree-task-document:v1:end -->
"""


def _document(text: str = TASKS) -> TaskDocument:
    parsed = parse_task_document(text)
    assert isinstance(parsed, TaskDocument), parsed
    return parsed



def _replace_once(source: str, old: str, new: str) -> str:
    assert source.count(old) == 1, old
    return source.replace(old, new, 1)



def test_read_existing_issue_task_records() -> None:
    document = _document()
    first, second = document.tasks

    assert first.id == "T001"
    assert first.state == "complete"
    assert second.id == "T003"
    assert second.state == "unfinished"
    assert second.prerequisites[0].task_id == "T001"
    qualified = second.prerequisites[1]
    assert isinstance(qualified, QualifiedTaskRef)
    assert qualified.issue_ref.slug == "OWNER/B-REPO#2"
    assert qualified.task_id == "T001"
    assert second.requirements == ("R71-10", "R71-03")
    assert isinstance(first.evidence, ResolvedEvidence)
    assert isinstance(first.evidence.resolved[0], DocumentedTestEvidence)
    assert isinstance(second.evidence, PendingEvidence)
    assert second.goals[0].rationale == "preserve the task for a new session"
    assert [task.order for task in document.tasks] == [0, 1]
    assert first.description == "Create v1 tasks in src/itree/tasks.py"
    assert second.acceptance == "The prerequisite identities are preserved."



def test_spec_kit_task_suffix_survives_local_and_qualified_references() -> None:
    document = _document(TASKS.replace("T001", "T000b"))
    provider, consumer = document.tasks
    assert provider.id == "T000b"
    local, qualified = consumer.prerequisites
    assert local.task_id == "T000b"
    assert isinstance(qualified, QualifiedTaskRef)
    assert qualified.issue_ref.slug == "OWNER/B-REPO#2"
    assert qualified.task_id == "T000b"


def test_plain_markdown_is_not_a_structured_task_document() -> None:
    document = _document("- [ ] T001 plain upstream text\n")
    assert not document.wrapped
    assert document.tasks == ()


@pytest.mark.parametrize(
    ("source", "reason"),
    [
        (_replace_once(TASKS, "- [x] T001", "- [X] T001"), "unsupported_task_wire"),
        (
            _replace_once(
                TASKS, "    order = 0\n", '    order = 0\n    state = "complete"\n'
            ),
            "unsupported_task_wire",
        ),
        (
            _replace_once(TASKS, "- [x] T001 id", "- [x] [ ] T001 id"),
            "unsupported_task_wire",
        ),
        (
            _replace_once(TASKS, "- [x] T001 id", "- [x] T999 id"),
            "unsupported_task_wire",
        ),
        (
            _replace_once(
                TASKS, '    acceptance = "Its checkbox and fields persist."\n', ""
            ),
            "unsupported_task_wire",
        ),
        (
            _replace_once(
                TASKS,
                "    prerequisites = []\n    requirements",
                '    requirements = ["R71-10"]\n    prerequisites = []\n    evidence',
            ),
            "unsupported_task_wire",
        ),
        (
            _replace_once(TASKS, '"kind":"documented_test"', '"kind":"tests"'),
            "unknown_evidence_kind",
        ),
        (
            _replace_once(
                TASKS,
                ',"report":{"repository":"dzackgarza/itree","issue_number":71,"attempt_id":"A-T015","report_id":"v1-box-and-fields"}',
                "",
            ),
            "unsupported_task_wire",
        ),
        (
            _replace_once(TASKS, '"issue_number":71', '"issue_number":"71"'),
            "unsupported_task_wire",
        ),
        (
            _replace_once(
                TASKS,
                '    prerequisites = ["T001", "OWNER/B-REPO#2:T001"]',
                '    prerequisites = ["#2:T001"]',
            ),
            "malformed_ref",
        ),
        (_replace_once(TASKS, "    order = 0\n", "    order = 1\n"), "invalid_order"),
        (
            _replace_once(
                TASKS,
                '"rationale":"preserve a completed task for handoff"',
                '"rationale":""',
            ),
            "unsupported_task_wire",
        ),
        (
            _replace_once(
                TASKS,
                '    acceptance = "Its checkbox and fields persist."',
                '    acceptance = "two\nlines"',
            ),
            "unsupported_task_wire",
        ),
    ],
)
def test_invalid_task_wire_has_one_closed_failure(source: str, reason: str) -> None:
    parsed = parse_task_document(source)

    assert isinstance(parsed, TaskWireFailure)
    assert parsed.reason == reason



def test_pending_and_resolved_evidence_cannot_be_combined() -> None:
    evidence = json.loads(TASKS.split("    evidence = ", 1)[1].splitlines()[0])
    assert isinstance(evidence, dict)
    evidence["pending"] = "inconsistent"
    source = _replace_once(
        TASKS,
        TASKS.split("    evidence = ", 1)[1].splitlines()[0],
        json.dumps(evidence, separators=(",", ":")),
    )

    parsed = parse_task_document(source)

    assert isinstance(parsed, TaskWireFailure)
    assert parsed.reason == "unsupported_task_wire"



def test_duplicate_task_ids_are_rejected() -> None:
    first = TASKS.split("- [ ] T003", 1)[0].split(
        "<!-- itree-task-document:v1:start -->\n", 1
    )[1]
    duplicate = (
        "<!-- itree-task-document:v1:start -->\n"
        + first
        + first.replace("    order = 0\n", "    order = 1\n")
        + "<!-- itree-task-document:v1:end -->\n"
    )

    parsed = parse_task_document(duplicate)

    assert isinstance(parsed, TaskWireFailure)
    assert parsed.reason == "duplicate_id"
