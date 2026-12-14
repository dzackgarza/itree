from __future__ import annotations

import json
import re
from typing import Literal

from pydantic import JsonValue, TypeAdapter, ValidationError

from .models import (
    TASK_ID_PATTERN,
    DeclaredOrder,
    EvidenceRef,
    GoalContribution,
    GoalId,
    IssueRef,
    LocalTaskRef,
    PendingEvidence,
    QualifiedTaskRef,
    RequirementId,
    ResolvedEvidence,
    TaskDocument,
    TaskId,
    TaskModel,
    TaskParseFailure,
    TaskPrerequisite,
    TaskRecord,
)


class TaskWireFailure(TaskModel):
    kind: Literal["task_parse_failure"] = "task_parse_failure"
    reason: TaskParseFailure
    detail: str
    task_id: TaskId | None = None
    source: str


TASK_DOCUMENT_START = "<!-- itree-task-document:v1:start -->\n"
TASK_DOCUMENT_END = "<!-- itree-task-document:v1:end -->"
TASK_FIRST_LINE = re.compile(
    rf"^- \[(?P<state>[ x])\] (?P<visible>{TASK_ID_PATTERN}) id = (?P<raw>[^\r\n]+)\n$"
)
TASK_CONTINUATION_LINE = re.compile(r"^    (?P<name>[a-z]+) = (?P<raw>[^\r\n]+)\n$")
TASK_CONTINUATION_NAMES = (
    "order",
    "prerequisites",
    "requirements",
    "evidence",
    "goals",
    "description",
    "acceptance",
)
EVIDENCE_ADAPTER: TypeAdapter[EvidenceRef] = TypeAdapter(EvidenceRef)
JSON_VALUE_ADAPTER: TypeAdapter[JsonValue] = TypeAdapter(JsonValue)


def _task_failure(
    source: str,
    reason: TaskParseFailure,
    detail: str,
    task_id: TaskId | None = None,
) -> TaskWireFailure:
    return TaskWireFailure(reason=reason, detail=detail, task_id=task_id, source=source)


def _json_object(pairs: list[tuple[str, JsonValue]]) -> dict[str, JsonValue]:
    result: dict[str, JsonValue] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _json_value(raw: str) -> JsonValue:
    assert "\n" not in raw and "\r" not in raw, raw
    return JSON_VALUE_ADAPTER.validate_python(
        json.loads(raw, object_pairs_hook=_json_object)
    )


def _prerequisites(
    raw: str,
) -> tuple[TaskPrerequisite, ...] | TaskParseFailure:
    value = _json_value(raw)
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        return "unsupported_task_wire"
    prerequisites: list[TaskPrerequisite] = []
    for item in value:
        assert isinstance(item, str)
        if re.fullmatch(TASK_ID_PATTERN, item):
            prerequisites.append(LocalTaskRef(task_id=TaskId(item)))
            continue
        qualified = re.fullmatch(
            rf"(?P<issue>[^/\s]+/[^/\s]+#[1-9][0-9]*):(?P<task>{TASK_ID_PATTERN})", item
        )
        if qualified is None:
            return "malformed_ref"
        prerequisites.append(
            QualifiedTaskRef(
                issue_ref=IssueRef.parse(qualified["issue"]),
                task_id=TaskId(qualified["task"]),
            )
        )
    return tuple(prerequisites)


def _requirements(raw: str) -> tuple[RequirementId, ...] | TaskParseFailure:
    value = _json_value(raw)
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item for item in value
    ):
        return "unsupported_task_wire"
    return tuple(RequirementId(item) for item in value if isinstance(item, str))


def _evidence(
    source: str, raw: str, task_id: TaskId
) -> PendingEvidence | ResolvedEvidence | TaskWireFailure:
    value = _json_value(raw)
    if not isinstance(value, dict) or len(value) != 1:
        return _task_failure(
            source,
            "unsupported_task_wire",
            "evidence expects exactly pending or resolved",
            task_id,
        )
    if "pending" in value:
        pending = value["pending"]
        if not isinstance(pending, str) or not pending:
            return _task_failure(
                source,
                "unsupported_task_wire",
                "pending evidence must be nonempty text",
                task_id,
            )
        return PendingEvidence(pending=pending)
    resolved = value.get("resolved")
    if not isinstance(resolved, list) or not resolved:
        return _task_failure(
            source,
            "unsupported_task_wire",
            "resolved evidence must be a nonempty array",
            task_id,
        )
    references: list[EvidenceRef] = []
    for reference in resolved:
        if not isinstance(reference, dict):
            return _task_failure(
                source,
                "unsupported_task_wire",
                "evidence reference must be an object",
                task_id,
            )
        kind = reference.get("kind")
        if kind not in ("issue_comment", "commit", "pull_request", "documented_test"):
            return _task_failure(
                source,
                "unknown_evidence_kind",
                f"unknown evidence kind: {kind!r}",
                task_id,
            )
        try:
            references.append(EVIDENCE_ADAPTER.validate_python(reference, strict=True))
        except ValidationError as error:
            return _task_failure(source, "unsupported_task_wire", str(error), task_id)
    return ResolvedEvidence(resolved=tuple(references))


def _goals(
    source: str, raw: str, task_id: TaskId
) -> tuple[GoalContribution, ...] | TaskWireFailure:
    value = _json_value(raw)
    if not isinstance(value, list):
        return _task_failure(
            source, "unsupported_task_wire", "goals must be an array", task_id
        )
    goals: list[GoalContribution] = []
    for item in value:
        if not isinstance(item, dict) or set(item) != {"id", "rationale"}:
            return _task_failure(
                source,
                "unsupported_task_wire",
                "each goal requires exactly id and rationale",
                task_id,
            )
        identifier = item["id"]
        rationale = item["rationale"]
        if (
            not isinstance(identifier, str)
            or not identifier
            or not isinstance(rationale, str)
            or not rationale
        ):
            return _task_failure(
                source,
                "unsupported_task_wire",
                "goal id and rationale must be nonempty",
                task_id,
            )
        goals.append(GoalContribution(id=GoalId(identifier), rationale=rationale))
    return tuple(goals)


def _parse_task_item(
    lines: tuple[str, ...], source: str, position: int
) -> TaskRecord | TaskWireFailure:
    first = TASK_FIRST_LINE.fullmatch(lines[0])
    if first is None or len(lines) != 8:
        return _task_failure(
            source,
            "unsupported_task_wire",
            "expected one complete eight-line task item",
        )
    try:
        identifier_value = _json_value(first["raw"])
    except (ValueError, TypeError, json.JSONDecodeError) as error:
        return _task_failure(source, "unsupported_task_wire", str(error))
    if not isinstance(identifier_value, str) or not re.fullmatch(
        TASK_ID_PATTERN, identifier_value
    ):
        return _task_failure(source, "missing_id", "task id must be a JSON T... string")
    task_id = TaskId(identifier_value)
    if first["visible"] != task_id:
        return _task_failure(
            source, "unsupported_task_wire", "visible and JSON task IDs differ", task_id
        )
    values: dict[str, str] = {"id": first["raw"]}
    for index, expected_name in enumerate(TASK_CONTINUATION_NAMES, start=1):
        match = TASK_CONTINUATION_LINE.fullmatch(lines[index])
        if match is None or match["name"] != expected_name:
            return _task_failure(
                source,
                "unsupported_task_wire",
                f"expected {expected_name} at member {index + 1}",
                task_id,
            )
        values[expected_name] = match["raw"]
    try:
        order_value = _json_value(values["order"])
        prerequisites = _prerequisites(values["prerequisites"])
        requirements = _requirements(values["requirements"])
        evidence = _evidence(source, values["evidence"], task_id)
        goals = _goals(source, values["goals"], task_id)
        description = _json_value(values["description"])
        acceptance = _json_value(values["acceptance"])
    except (ValueError, TypeError, json.JSONDecodeError) as error:
        return _task_failure(source, "unsupported_task_wire", str(error), task_id)
    if isinstance(prerequisites, str):
        return _task_failure(
            source, prerequisites, "invalid prerequisite list", task_id
        )
    if isinstance(requirements, str):
        return _task_failure(source, requirements, "invalid requirement list", task_id)
    if isinstance(evidence, TaskWireFailure):
        return evidence
    if isinstance(goals, TaskWireFailure):
        return goals
    if (
        not isinstance(order_value, int)
        or isinstance(order_value, bool)
        or order_value < 0
    ):
        return _task_failure(
            source, "invalid_order", "order must be a nonnegative JSON integer", task_id
        )
    if order_value != position:
        return _task_failure(
            source,
            "invalid_order",
            f"order {order_value} does not equal item position {position}",
            task_id,
        )
    if not isinstance(description, str) or not isinstance(acceptance, str):
        return _task_failure(
            source,
            "unsupported_task_wire",
            "description and acceptance must be JSON strings",
            task_id,
        )
    return TaskRecord(
        id=task_id,
        order=DeclaredOrder(order_value),
        state="complete" if first["state"] == "x" else "unfinished",
        prerequisites=prerequisites,
        requirements=requirements,
        evidence=evidence,
        goals=goals,
        description=description,
        acceptance=acceptance,
    )


def parse_task_document(source: str) -> TaskDocument | TaskWireFailure:
    if TASK_DOCUMENT_START not in source and TASK_DOCUMENT_END not in source:
        return TaskDocument(wrapped=False, tasks=())
    if source.count(TASK_DOCUMENT_START) != 1 or source.count(TASK_DOCUMENT_END) != 1:
        return _task_failure(
            source, "ambiguous_span", "expected exactly one v1 document wrapper"
        )
    start = source.index(TASK_DOCUMENT_START)
    end = source.index(TASK_DOCUMENT_END)
    if end < start:
        return _task_failure(source, "ambiguous_span", "v1 end precedes start")
    inner_start = start + len(TASK_DOCUMENT_START)
    inner = source[inner_start:end]
    lines = tuple(inner.splitlines(keepends=True))
    tasks: list[TaskRecord] = []
    cursor = 0
    while cursor < len(lines):
        line = lines[cursor]
        if line.startswith("- ["):
            if cursor + 8 > len(lines):
                return _task_failure(
                    source, "unsupported_task_wire", "task item is truncated"
                )
            item_source = "".join(lines[cursor : cursor + 8])
            record = _parse_task_item(
                lines[cursor : cursor + 8], item_source, len(tasks)
            )
            if isinstance(record, TaskWireFailure):
                return record
            tasks.append(record)
            cursor += 8
            continue
        cursor += 1
    seen: set[TaskId] = set()
    for task in tasks:
        if task.id in seen:
            return _task_failure(
                source, "duplicate_id", f"duplicate task ID {task.id}", task.id
            )
        seen.add(task.id)
    return TaskDocument(wrapped=True, tasks=tuple(tasks))
