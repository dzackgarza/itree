#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# dependencies = [
#   "cyclopts>=2.0",
#   "networkx>=3.0",
#   "pydantic>=2.0",
# ]
# ///
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from collections.abc import Callable
from pathlib import Path
from typing import Literal, TypeVar

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
    __package__ = "itree"
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from itree.github import fixture_repo_create_args, verify_fixture_marker
from itree.models import FixtureState

PIN = "0e80c9679e6f6bfd55e13cbcf193d297c5207117"
MUTATION_ALIAS_LIMIT = 5

type JsonValue = (
    str | int | float | bool | None | list[JsonValue] | dict[str, JsonValue]
)
last_mutation_at = 0.0
last_mutation_wall_at: float | None = None
_mutation_gate = threading.Lock()
_phase_registry_lock = threading.RLock()
_phase_operation_ids: dict[tuple[Path, str], int] = {}
_request_local = threading.local()
_stop_requested = threading.Event()


class MutationStart(BaseModel):
    model_config = ConfigDict(frozen=True)

    content_objects: int = Field(ge=1)
    required_start_interval_seconds: float = Field(gt=0)
    previous_mutation_started_at: float | None
    mutation_started_at: float = Field(gt=0)
    pacing_seconds: float = Field(ge=0)


class RequestTiming(BaseModel):
    model_config = ConfigDict(frozen=True)

    api_seconds: float = Field(ge=0)
    pacing_seconds: float = Field(ge=0)


def _timing() -> RequestTiming:
    value = getattr(_request_local, "timing", None)
    assert isinstance(value, RequestTiming), "timing is only available after a mutation"
    return value


def _begin_mutation(command: list[str]) -> float:
    global last_mutation_at, last_mutation_wall_at
    if _stop_requested.is_set():
        raise FixtureRecoveryError("another comment family failed; no new mutation")
    with _mutation_gate:
        if _stop_requested.is_set():
            raise FixtureRecoveryError("another comment family failed; no new mutation")
        started = time.perf_counter()
        content_objects = _content_units(command)
        required_interval = max(1.0, 0.75 * content_objects)
        remaining = required_interval - (time.perf_counter() - last_mutation_at)
        if remaining > 0 and last_mutation_at != 0.0:
            time.sleep(remaining)
        mutation_started = time.perf_counter()
        assert last_mutation_at == 0.0 or (
            mutation_started - last_mutation_at >= required_interval
        )
        previous_wall_at = last_mutation_wall_at
        last_mutation_at = mutation_started
        last_mutation_wall_at = time.time()
        pacing = MutationStart(
            content_objects=content_objects,
            required_start_interval_seconds=required_interval,
            previous_mutation_started_at=previous_wall_at,
            mutation_started_at=last_mutation_wall_at,
            pacing_seconds=time.perf_counter() - started,
        )
        _request_local.mutation_start = pacing
        return pacing.pacing_seconds


class FixtureCommandError(RuntimeError):
    def __init__(
        self,
        command: list[str],
        result: subprocess.CompletedProcess[str],
        elapsed: float,
    ) -> None:
        self.result = result
        super().__init__(
            f"command failed after {elapsed:.3f}s: {command!r}\n"
            f"stdout={result.stdout}\nstderr={result.stderr}"
        )


def _is_mutation(command: list[str]) -> bool:
    if command[0] == "git" and command[1] == "push":
        return True
    if (
        command[0] == "gh"
        and command[1] == "issue"
        and command[2] in ("create", "edit")
    ):
        return True
    if command[0] == "gh" and command[1] == "api" and command[2] == "graphql":
        return any("mutation " in argument for argument in command[3:])
    return (
        command[:3] == ["gh", "api", "-X"]
        and len(command) > 3
        and command[3] in ("POST", "PATCH", "PUT", "DELETE")
    )


def _content_units(command: list[str]) -> int:
    if command[:3] != ["gh", "api", "graphql"]:
        return 1
    text = "\n".join(command[3:])
    return max(
        1,
        text.count(":createIssue(input:")
        + text.count(":createPullRequest(input:")
        + text.count(":createGitTag(input:")
        + text.count(":createRef(input:")
        + text.count(":addComment(input:")
        + text.count(":addSubIssue(input:"),
    )


def run(
    command: list[str], *, cwd: Path | None = None, input_text: str | None = None
) -> subprocess.CompletedProcess[str]:
    pace_seconds = _begin_mutation(command) if _is_mutation(command) else 0.0
    started = time.perf_counter()
    result = subprocess.run(
        command,
        cwd=cwd,
        input=input_text,
        text=True,
        capture_output=True,
        check=False,
        env={**os.environ, "GH_DEBUG": "api"}
        if command[:3] == ["gh", "api", "graphql"] and _is_mutation(command)
        else None,
    )
    elapsed = time.perf_counter() - started
    if _is_mutation(command):
        _request_local.timing = RequestTiming(
            api_seconds=elapsed, pacing_seconds=pace_seconds
        )
        mutation_start = getattr(_request_local, "mutation_start", None)
        assert isinstance(mutation_start, MutationStart)
        print(
            "FIXTURE-MUTATION "
            + json.dumps(
                {
                    **mutation_start.model_dump(mode="json"),
                    "api_seconds": elapsed,
                    "exit": result.returncode,
                },
                sort_keys=True,
            ),
            flush=True,
        )
    print(
        f"FIXTURE-STEP seconds={elapsed:.6f} pacing_seconds={pace_seconds:.6f} exit={result.returncode} command={json.dumps(command)}",
        flush=True,
    )
    if result.returncode != 0:
        print("FIXTURE-STEP-STDOUT " + json.dumps(result.stdout), file=sys.stderr)
        print("FIXTURE-STEP-STDERR " + json.dumps(result.stderr), file=sys.stderr)
        raise FixtureCommandError(command, result, elapsed)
    return result


type Family = Literal[
    "createIssue",
    "createPullRequest",
    "addComment",
    "addSubIssue",
    "readIssueCatalog",
    "readCommentCatalog",
    "readPullRequestCatalog",
    "createGitTag",
    "createRef",
]
type JsonObject = dict[str, JsonValue]


class FamilyResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    objects: dict[str, JsonObject]


class FamilyRecord(BaseModel):
    model_config = ConfigDict(frozen=True)

    schema_version: Literal[1]
    family: Family
    operation_id: str = Field(min_length=1)
    object_ids: dict[str, str]
    object_count: int = Field(ge=0)
    result: FamilyResult
    api_seconds: float = Field(gt=0)
    pacing_seconds: float = Field(ge=0)
    written_at: float


_Result = TypeVar("_Result")


def _run_comment_job(job: Callable[[], _Result], family: str) -> _Result:
    if _stop_requested.is_set():
        raise FixtureRecoveryError(
            f"{family} was not started because another comment family failed"
        )
    try:
        return job()
    except BaseException:
        _stop_requested.set()
        raise


def _comment_task(
    executor: ThreadPoolExecutor, job: Callable[[], _Result], family: str
) -> Future[_Result]:
    if _stop_requested.is_set():
        raise FixtureRecoveryError(
            f"{family} was not submitted because another comment family failed"
        )
    try:
        return executor.submit(_run_comment_job, job, family)
    except BaseException as error:
        _stop_requested.set()
        raise FixtureRecoveryError(
            f"{family} could not be submitted; recovery is preserved"
        ) from error


def _comment_result(
    executor: ThreadPoolExecutor, future: Future[_Result], family: str
) -> _Result:
    try:
        return future.result()
    except BaseException as error:
        _stop_requested.set()
        executor.shutdown(wait=True, cancel_futures=True)
        raise FixtureRecoveryError(
            f"{family} failed; independent family results have settled and recovery is preserved"
        ) from error


def comments(
    slug: str, number: int, bodies: list[str], root: Path
) -> list[tuple[int, str]]:
    _, identifiers = add_ordered_comments(slug, number, bodies, root)
    return [
        (
            identifier,
            f"https://github.com/{slug}/issues/{number}#issuecomment-{identifier}",
        )
        for identifier in identifiers
    ]


def add_comment_phase(
    slug: str,
    root: Path,
    operation_prefix: str,
    specifications: list[tuple[int, str]],
) -> dict[str, JsonObject]:
    assert specifications
    results: dict[str, JsonObject] = {}
    completed = _completed(root)
    family_records = [
        record for key, record in completed.items() if key.startswith(operation_prefix)
    ]
    missing: list[tuple[str, int, str]] = []
    for index, (number, body) in enumerate(specifications):
        label = f"{number}:{index}"
        live = _matching_live_comment(slug, number, body, root)
        saved_versions = [
            objects[label]
            for record in family_records
            if label in (objects := _objects(record))
        ]
        if live is None and saved_versions:
            raise FixtureRecoveryError(
                f"journaled tail comment is absent from the live family: {label}"
            )
        if live is not None and any(
            saved["id"] != live["id"] or saved["databaseId"] != live["databaseId"]
            for saved in saved_versions
        ):
            raise FixtureRecoveryError(
                f"journaled tail comment identity changed: {label}"
            )
        if live is None:
            missing.append((label, number, body))
        else:
            results[label] = live
    for offset in range(0, len(missing), 5):
        batch = missing[offset : offset + 5]
        operation_id = _phase_operation_id(root, operation_prefix)
        fields = [
            f"c{index:03d}:addComment(input:{{subjectId:{json.dumps(str(_live_issue(slug, number, root)['id']))},body:{json.dumps(body)}}}){{commentEdge{{node{{databaseId id url body}}}}}}"
            for index, (_label, number, body) in enumerate(batch)
        ]
        query = "mutation WorkPackageCommentTail {" + " ".join(fields) + "}"
        assert len(fields) * 3 <= 500_000
        assert len(query.encode("utf-8")) < 120_000
        response = _graphql_response(query)
        elapsed = _timing().api_seconds
        created = _record_family_response(
            root,
            "addComment",
            operation_id,
            response,
            {
                f"c{index:03d}": label
                for index, (label, _number, _body) in enumerate(batch)
            },
            {
                f"c{index:03d}": body
                for index, (_label, _number, body) in enumerate(batch)
            },
            elapsed,
        )
        for (label, number, body), record in zip(batch, created.values(), strict=True):
            assert record["body"] == body
            results[label] = record
            _live_comments(slug, number, root).append(record)
    return results


class FixtureRecoveryError(RuntimeError):
    pass


def _phase_operation_id(
    root: Path,
    prefix: str,
    family: Literal["addComment", "createIssue", "createRef"] = "addComment",
) -> str:
    with _phase_registry_lock:
        key = (root, prefix)
        serial = _phase_operation_ids.get(key)
        if serial is None:
            serial = sum(
                record.family == family and record.operation_id.startswith(prefix)
                for record in _completed(root).values()
            )
        _phase_operation_ids[key] = serial + 1
        return f"{prefix}-{serial:03d}"


def _journal_path(root: Path) -> Path:
    if root.name != "acceptance":
        return root / "family-journal.jsonl"
    return root.parent.parent / f"{root.parent.name}-family-journal.jsonl"


def _records(root: Path) -> list[FamilyRecord]:
    path = _journal_path(root)
    if not path.exists():
        return []
    try:
        with _phase_registry_lock:
            return [
                FamilyRecord.model_validate_json(line)
                for line in path.read_text(encoding="utf-8").splitlines()
            ]
    except ValueError as error:
        raise FixtureRecoveryError(
            f"recovery requires schema_version=1 native-ID request records in {path}; "
            "the preserved legacy journal is not sufficient for no-duplicate resume"
        ) from error


def _completed(root: Path) -> dict[str, FamilyRecord]:
    creations = [
        record
        for record in _records(root)
        if record.family
        in (
            "createIssue",
            "createPullRequest",
            "addComment",
            "addSubIssue",
            "createGitTag",
            "createRef",
        )
    ]
    records: dict[str, FamilyRecord] = {}
    for record in creations:
        if record.operation_id in records:
            raise FixtureRecoveryError(
                f"duplicate completed operation id: {record.operation_id}"
            )
        records[record.operation_id] = record
    return records


def _remember(
    root: Path,
    family: Family,
    operation_id: str,
    objects: dict[str, JsonObject],
    api_seconds: float,
    pacing_seconds: float,
) -> None:
    object_ids: dict[str, str] = {}
    for alias, result in objects.items():
        identifier = result.get("id")
        if not isinstance(identifier, str) or not identifier:
            raise FixtureRecoveryError(
                f"operation {operation_id} has no native GraphQL id for {alias}: {result}"
            )
        object_ids[alias] = identifier
    record = FamilyRecord(
        schema_version=1,
        family=family,
        operation_id=operation_id,
        object_ids=object_ids,
        object_count=len(object_ids),
        result=FamilyResult(objects=objects),
        api_seconds=api_seconds,
        pacing_seconds=pacing_seconds,
        written_at=time.time(),
    )
    path = _journal_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with _phase_registry_lock, path.open("a", encoding="utf-8") as journal:
        journal.write(
            json.dumps(
                record.model_dump(mode="json"), sort_keys=True, separators=(",", ":")
            )
            + "\n"
        )
        journal.flush()
        os.fsync(journal.fileno())


def _objects(record: FamilyRecord) -> dict[str, JsonObject]:
    return record.result.objects


def _json_objects(raw: str) -> list[JsonObject]:
    return TypeAdapter(list[JsonObject]).validate_python(json.loads(raw))


def _json_object(raw: str) -> JsonObject:
    return TypeAdapter(JsonObject).validate_python(json.loads(raw))


def _record_family_response(
    root: Path,
    family: Literal["createIssue", "addComment"],
    operation_id: str,
    response: JsonObject,
    aliases: dict[str, str],
    expected_bodies: dict[str, str],
    api_seconds: float,
) -> dict[str, JsonObject]:
    created: dict[str, JsonObject] = {}
    data = response.get("data")
    for alias, key in aliases.items():
        if not isinstance(data, dict):
            break
        node = data.get(alias)
        if not isinstance(node, dict):
            continue
        try:
            result = _response_for_family(family, node)
        except AssertionError, KeyError, TypeError:
            continue
        if result.get("body") != expected_bodies[alias]:
            continue
        identifier = result.get("id")
        if not isinstance(identifier, str) or not identifier:
            continue
        created[key] = result
    if created:
        _remember(
            root, family, operation_id, created, api_seconds, _timing().pacing_seconds
        )
    if len(created) != len(aliases) or response.get("errors"):
        raise FixtureRecoveryError(
            f"mutation {operation_id} returned failed or invalid aliases; "
            f"valid native IDs were persisted before this error: {response}"
        )
    return created


def _node_id(slug: str, number: int) -> str:
    return run(
        [
            "gh",
            "issue",
            "view",
            str(number),
            "--repo",
            slug,
            "--json",
            "id",
            "--jq",
            ".id",
        ]
    ).stdout.strip()


def _repository_id(slug: str) -> str:
    return run(["gh", "api", f"repos/{slug}", "--jq", ".node_id"]).stdout.strip()


def _response_for_family(
    family: str, node: dict[str, JsonValue]
) -> dict[str, JsonValue]:
    if family == "addComment":
        candidate = node["commentEdge"]
        assert isinstance(candidate, dict), node
        value = candidate["node"]
        assert isinstance(value, dict), node
        return value
    if family == "createIssue":
        candidate = node["issue"]
        assert isinstance(candidate, dict), node
        return candidate
    if family == "createPullRequest":
        candidate = node["pullRequest"]
        assert isinstance(candidate, dict), node
        return candidate
    assert family == "addSubIssue", family
    candidate = node["subIssue"]
    assert isinstance(candidate, dict), node
    return candidate


def _number(value: JsonValue) -> int:
    assert isinstance(value, int) and not isinstance(value, bool), value
    return value


def _graphql_response(query: str) -> JsonObject:
    try:
        return _json_object(
            run(["gh", "api", "graphql", "-f", f"query={query}"]).stdout
        )
    except FixtureCommandError as error:
        try:
            document = _json_object(error.result.stdout)
        except UnicodeDecodeError, json.JSONDecodeError, ValueError:
            raise error
        if "data" not in document and "errors" not in document:
            raise error
        return document


def _batch_graphql(
    slug: str,
    root: Path,
    family: Literal["createIssue", "createPullRequest", "addComment", "addSubIssue"],
    input_value: JsonObject,
    key: str,
    expected_body: str | None = None,
) -> JsonObject:
    if family == "createIssue":
        result_selection = "issue{number id body title url}"
    elif family == "createPullRequest":
        result_selection = "pullRequest{number id url body}"
    elif family == "addComment":
        result_selection = "commentEdge{node{databaseId id url body}}"
    else:
        result_selection = "subIssue{number id}"
    arguments = ",".join(
        f"{key}:{json.dumps(value)}" for key, value in input_value.items()
    )
    alias = "m000"
    query = f"mutation WorkPackageFamily {{{alias}:{family}(input:{{{arguments}}}){{{result_selection}}}}}"
    response = _graphql_response(query)
    elapsed = _timing().api_seconds
    assert "errors" not in response and isinstance(response.get("data"), dict), response
    data = response["data"]
    assert isinstance(data, dict), response
    node = data[alias]
    assert isinstance(node, dict), response
    result = _response_for_family(family, node)
    if expected_body is not None:
        assert result.get("body") == expected_body, {
            "operation": family,
            "result": result,
        }
    _remember(root, family, key, {"m000": result}, elapsed, _timing().pacing_seconds)
    return result


_issue_catalogs: dict[tuple[str, Path], list[JsonObject]] = {}
_comment_catalogs: dict[tuple[str, Path, int], list[JsonObject]] = {}


def _live_issues(slug: str, root: Path) -> list[JsonObject]:
    cache_key = (slug, root)
    cached = _issue_catalogs.get(cache_key)
    if cached is not None:
        return cached
    started = time.perf_counter()
    records = _json_objects(
        run(
            [
                "gh",
                "issue",
                "list",
                "--repo",
                slug,
                "--state",
                "all",
                "--limit",
                "100",
                "--json",
                "number,id,title,body,url",
            ]
        ).stdout
    )
    elapsed = time.perf_counter() - started
    objects = {str(record["title"]): record for record in records}
    if len(objects) != len(records):
        raise FixtureRecoveryError("fixture issue titles are not unique")
    _remember(
        root,
        "readIssueCatalog",
        f"readIssueCatalog:{time.time_ns()}",
        objects,
        elapsed,
        0.0,
    )
    _issue_catalogs[cache_key] = records
    return records


def _live_issue(slug: str, number: int, root: Path) -> JsonObject:
    return run_json_view(slug, number, root)


def run_json_view(slug: str, number: int, root: Path) -> JsonObject:
    for record in _live_issues(slug, root):
        if record["number"] == number:
            return record
    raise FixtureRecoveryError(f"journaled issue #{number} is absent from {slug}")


def issue(
    slug: str, title: str, body: str, root: Path, *, self_referential: bool = False
) -> int:
    operation_id = f"createIssue:{title}"
    existing = next(
        (record for record in _live_issues(slug, root) if record["title"] == title),
        None,
    )
    if existing is not None:
        number = _number(existing["number"])
        if not self_referential and existing["body"] != body:
            raise FixtureRecoveryError(
                f"immutable issue body differs for {title}: {existing['body']!r}"
            )
        completed = _completed(root).get(operation_id)
        if completed is not None:
            recorded = _objects(completed)["m000"]
            if recorded["id"] != existing["id"] or recorded["number"] != number:
                raise FixtureRecoveryError(
                    f"journaled issue identity changed for {title}: "
                    f"journal={recorded}, live={existing}"
                )
        return number
    if operation_id in _completed(root):
        raise FixtureRecoveryError(
            f"journaled issue is absent before mutation: {operation_id}"
        )
    result = _batch_graphql(
        slug,
        root,
        "createIssue",
        {"repositoryId": _repository_id(slug), "title": title, "body": body},
        operation_id,
        body,
    )
    _live_issues(slug, root).append(result)
    return _number(result["number"])


def ensure_issue_body(slug: str, number: int, body: str, root: Path) -> None:
    existing = _live_issue(slug, number, root)
    if existing["body"] == body:
        return
    run(["gh", "issue", "edit", str(number), "--repo", slug, "--body", body])
    existing["body"] = body


def _phase_comment(phase: dict[str, JsonObject], number: int, body: str) -> JsonObject:
    matches = [
        result
        for label, result in phase.items()
        if label.startswith(f"{number}:") and result["body"] == body
    ]
    if len(matches) != 1:
        raise FixtureRecoveryError(
            f"expected one comment for {number} with body={body!r}; found={len(matches)}"
        )
    return matches[0]


def create_issue_family(
    slug: str, root: Path, specifications: list[tuple[str, str]]
) -> None:
    live = _live_issues(slug, root)
    by_title = {str(record["title"]): record for record in live}
    operation_id = "createIssue:fixture-family-v1"
    completed = _completed(root)
    family_records = [
        completed[key]
        for key in completed
        if key == operation_id or key.startswith(f"{operation_id}-recovery-")
    ]
    for title, _body in specifications:
        existing = by_title.get(title)
        saved_versions = [
            objects[title]
            for record in family_records
            if title in (objects := _objects(record))
        ]
        if existing is None and saved_versions:
            raise FixtureRecoveryError(
                f"journaled issue is absent from the live family: {title}"
            )
        if existing is not None and any(
            saved["id"] != existing["id"] or saved["number"] != existing["number"]
            for saved in saved_versions
        ):
            raise FixtureRecoveryError(
                f"journaled issue family identity changed at {title}"
            )
    missing = [(title, body) for title, body in specifications if title not in by_title]
    for title, body in specifications:
        existing = by_title.get(title)
        if (
            existing is not None
            and title
            not in (
                "Roadmap: Work package acceptance",
                "Work package acceptance unit",
            )
            and existing["body"] != body
        ):
            raise FixtureRecoveryError(
                f"immutable issue body differs for {title}: {existing['body']!r}"
            )
    if not missing:
        return
    base_operation_id = (
        operation_id
        if not family_records
        else f"{operation_id}-recovery-{len(family_records)}"
    )
    repository_id = _repository_id(slug)
    for offset in range(0, len(missing), MUTATION_ALIAS_LIMIT):
        batch = missing[offset : offset + MUTATION_ALIAS_LIMIT]
        assert len(batch) <= MUTATION_ALIAS_LIMIT
        operation_id = _phase_operation_id(root, base_operation_id, "createIssue")
        fields = [
            f"i{index:03d}:createIssue(input:{{repositoryId:{json.dumps(repository_id)},title:{json.dumps(title)},body:{json.dumps(body)}}}){{issue{{number id body title url}}}}"
            for index, (title, body) in enumerate(batch)
        ]
        query = "mutation WorkPackageIssueFamily {" + " ".join(fields) + "}"
        assert len(fields) <= MUTATION_ALIAS_LIMIT
        assert len(fields) * 2 <= 500_000
        assert len(query.encode("utf-8")) < 120_000
        response = _graphql_response(query)
        elapsed = _timing().api_seconds
        created = _record_family_response(
            root,
            "createIssue",
            operation_id,
            response,
            {f"i{index:03d}": title for index, (title, _body) in enumerate(batch)},
            {f"i{index:03d}": body for index, (_title, body) in enumerate(batch)},
            elapsed,
        )
        live.extend(created.values())
        for result in created.values():
            _comment_catalogs.setdefault((slug, root, _number(result["number"])), [])


def create_pull_request(slug: str, root: Path) -> tuple[int, str]:
    operation_id = "createPullRequest:fixture-pull-request"
    started = time.perf_counter()
    records = _json_objects(
        run(
            [
                "gh",
                "pr",
                "list",
                "--repo",
                slug,
                "--state",
                "all",
                "--head",
                "pull-request-source",
                "--json",
                "number,id,body,title,url,headRefName,baseRefName",
            ]
        ).stdout
    )
    elapsed = time.perf_counter() - started
    _remember(
        root,
        "readPullRequestCatalog",
        f"readPullRequestCatalog:{time.time_ns()}",
        {str(record["number"]): record for record in records},
        elapsed,
        0.0,
    )
    matches = [
        record
        for record in records
        if record["headRefName"] == "pull-request-source"
        and record["baseRefName"] == "main"
        and record["title"] == "Fixture pull request"
    ]
    if len(matches) > 1:
        raise FixtureRecoveryError(f"duplicate fixture pull requests: {matches}")
    if matches:
        existing = matches[0]
        if existing["body"] != "Real pull request for source classification.":
            raise FixtureRecoveryError(f"fixture pull request body changed: {existing}")
        completed = _completed(root).get(operation_id)
        if (
            completed is not None
            and _objects(completed)["m000"]["id"] != existing["id"]
        ):
            raise FixtureRecoveryError("journaled pull request identity changed")
        return _number(existing["number"]), str(existing["url"])
    if operation_id in _completed(root):
        raise FixtureRecoveryError("journaled pull request is absent before mutation")
    result = _batch_graphql(
        slug,
        root,
        "createPullRequest",
        {
            "repositoryId": _repository_id(slug),
            "baseRefName": "main",
            "headRefName": "pull-request-source",
            "title": "Fixture pull request",
            "body": "Real pull request for source classification.",
        },
        operation_id,
        "Real pull request for source classification.",
    )
    return _number(result["number"]), str(result["url"])


def _live_comments(slug: str, number: int, root: Path) -> list[JsonObject]:
    cache_key = (slug, root, number)
    cached = _comment_catalogs.get(cache_key)
    if cached is not None:
        return cached
    owner, name = slug.split("/", 1)
    comments: list[JsonObject] = []
    objects: dict[str, JsonObject] = {}
    cursor: str | None = None
    api_seconds = 0.0
    while True:
        started = time.perf_counter()
        response = _json_object(
            run(
                [
                    "gh",
                    "api",
                    "graphql",
                    "-f",
                    "query=query WorkPackageComments($owner:String!,$name:String!,$number:Int!,$after:String){repository(owner:$owner,name:$name){issue(number:$number){comments(first:100,after:$after){nodes{id databaseId body url}pageInfo{hasNextPage endCursor}}}}}",
                    "-F",
                    f"owner={owner}",
                    "-F",
                    f"name={name}",
                    "-F",
                    f"number={number}",
                    *(["-f", f"after={cursor}"] if cursor is not None else []),
                ]
            ).stdout
        )
        api_seconds += time.perf_counter() - started
        data = response["data"]
        assert isinstance(data, dict), response
        repository = data["repository"]
        assert isinstance(repository, dict), response
        issue_record = repository["issue"]
        assert isinstance(issue_record, dict), response
        connection = issue_record["comments"]
        assert isinstance(connection, dict), response
        nodes = TypeAdapter(list[JsonObject]).validate_python(connection["nodes"])
        comments.extend(nodes)
        for comment_record in nodes:
            objects[str(comment_record["databaseId"])] = comment_record
        page_info = connection["pageInfo"]
        assert isinstance(page_info, dict), response
        if page_info["hasNextPage"] is not True:
            break
        next_cursor = page_info["endCursor"]
        assert isinstance(next_cursor, str) and next_cursor, response
        cursor = next_cursor
    _remember(
        root,
        "readCommentCatalog",
        f"readCommentCatalog:{number}:{time.time_ns()}",
        objects,
        api_seconds,
        0.0,
    )
    _comment_catalogs[cache_key] = comments
    return comments


def _matching_live_comment(
    slug: str, number: int, body: str, root: Path
) -> JsonObject | None:
    matches = [
        record
        for record in _live_comments(slug, number, root)
        if record["body"] == body
    ]
    if len(matches) > 1:
        raise FixtureRecoveryError(
            f"duplicate live comments for issue #{number} and expected body"
        )
    return matches[0] if matches else None


def _validate_completed_comment(
    record: FamilyRecord, live: JsonObject | None
) -> JsonObject:
    if live is None:
        raise FixtureRecoveryError(
            f"journaled comment is absent before mutation: {record.operation_id}"
        )
    for saved in _objects(record).values():
        if saved["id"] != live["id"] or saved["databaseId"] != live["databaseId"]:
            raise FixtureRecoveryError(
                f"journaled comment identity changed: saved={saved}, live={live}"
            )
    return live


def comment(slug: str, number: int, body: str, root: Path) -> tuple[int, str]:
    operation_id = f"addComment:{number}:{body}"
    completed = _completed(root).get(operation_id)
    live = _matching_live_comment(slug, number, body, root)
    if completed is not None:
        live = _validate_completed_comment(completed, live)
    if live is not None:
        return _number(live["databaseId"]), str(live["url"])
    result = _batch_graphql(
        slug,
        root,
        "addComment",
        {"subjectId": str(_live_issue(slug, number, root)["id"]), "body": body},
        operation_id,
        body,
    )
    _live_comments(slug, number, root).append(result)
    return _number(result["databaseId"]), str(result["url"])


def add_ordered_comments(
    slug: str, number: int, bodies: list[str], root: Path
) -> tuple[list[str], list[int]]:
    assert bodies
    subject_id = str(_live_issue(slug, number, root)["id"])
    records_by_index: dict[int, JsonObject] = {}
    completed = _completed(root)
    for index, body in enumerate(bodies):
        live = _matching_live_comment(slug, number, body, root)
        records = [
            record
            for record in completed.values()
            if record.family == "addComment"
            and record.operation_id.startswith(f"addComment:{number}:batch-")
            and str(index) in record.object_ids
        ]
        if len(records) > 1:
            raise FixtureRecoveryError(
                f"duplicate completed batch ownership for comment {index}"
            )
        if records:
            record = records[0]
            saved = _objects(record)[str(index)]
            if live is None:
                raise FixtureRecoveryError(
                    f"journaled ordered comment {index} is absent: {record.operation_id}"
                )
            if saved["body"] != body:
                raise FixtureRecoveryError(
                    f"journaled ordered comment body changed: {saved}, {body}"
                )
            if record.object_ids[str(index)] != live["id"] or saved["id"] != live["id"]:
                raise FixtureRecoveryError(
                    f"journaled ordered comment identity changed: {saved}, {live}"
                )
        if live is not None:
            records_by_index[index] = live
    batch_size = min(5, len(bodies))
    for offset in range(0, len(bodies), batch_size):
        missing = [
            index
            for index in range(offset, min(offset + batch_size, len(bodies)))
            if index not in records_by_index
        ]
        if not missing:
            continue
        operation_id = f"addComment:{number}:batch-{offset:03d}"
        recovery = 0
        while operation_id in completed:
            recovery += 1
            operation_id = f"addComment:{number}:batch-{offset:03d}-recovery-{recovery}"
        fields = [
            f"m{index:03d}:addComment(input:{{subjectId:{json.dumps(subject_id)},body:{json.dumps(bodies[index])}}}){{commentEdge{{node{{databaseId id url body}}}}}}"
            for index in missing
        ]
        query = "mutation WorkPackageComments {" + " ".join(fields) + "}"
        assert len(fields) * 3 <= 500_000
        assert len(query.encode("utf-8")) < 120_000
        response = _graphql_response(query)
        elapsed = _timing().api_seconds
        created = _record_family_response(
            root,
            "addComment",
            operation_id,
            response,
            {f"m{index:03d}": str(index) for index in missing},
            {f"m{index:03d}": bodies[index] for index in missing},
            elapsed,
        )
        for raw_index, created_record in created.items():
            records_by_index[int(raw_index)] = created_record
        _live_comments(slug, number, root).extend(created.values())
    ids = [
        _number(records_by_index[index]["databaseId"]) for index in range(len(bodies))
    ]
    assert ids == sorted(ids), f"comment database IDs are not ordered: {ids}"
    return bodies, ids


def _assert_origin(slug: str, checkout: Path) -> None:
    origin = run(["git", "remote", "get-url", "origin"], cwd=checkout).stdout.strip()
    if origin.startswith("git@"):
        origin_slug = origin.split(":", 1)[1].removesuffix(".git")
    else:
        origin_slug = (
            urllib.parse.urlsplit(origin).path.removeprefix("/").removesuffix(".git")
        )
    if origin_slug.casefold() != slug.casefold():
        raise FixtureRecoveryError(
            f"recovery slug does not match origin: expected={slug}, found={origin_slug}"
        )


def _assert_default_main(slug: str, checkout: Path) -> str:
    remote = _json_object(
        run(
            ["gh", "repo", "view", slug, "--json", "nameWithOwner,defaultBranchRef"]
        ).stdout
    )
    assert remote["nameWithOwner"] == slug, remote
    default_branch = remote["defaultBranchRef"]
    assert isinstance(default_branch, dict), remote
    if default_branch["name"] != "main":
        run(["gh", "repo", "edit", slug, "--default-branch", "main"])
        remote = _json_object(
            run(
                [
                    "gh",
                    "repo",
                    "view",
                    slug,
                    "--json",
                    "nameWithOwner,defaultBranchRef",
                ]
            ).stdout
        )
        default_branch = remote["defaultBranchRef"]
        assert isinstance(default_branch, dict), remote
    if default_branch["name"] != "main":
        raise FixtureRecoveryError(f"remote default branch is not main: {remote}")
    local_main = run(
        ["git", "rev-parse", "refs/heads/main"], cwd=checkout
    ).stdout.strip()
    remote_main = run(
        ["gh", "api", f"repos/{slug}/git/ref/heads/main", "--jq", ".object.sha"]
    ).stdout.strip()
    if remote_main != local_main:
        raise FixtureRecoveryError(
            f"main SHA differs: local={local_main}, remote={remote_main}"
        )
    return local_main


def _refs(output: str) -> dict[str, str]:
    return {
        parts[1]: parts[0]
        for line in output.splitlines()
        if len(parts := line.split("\t", 1)) == 2
    }


def _configure_lfs_policy(checkout: Path) -> None:
    files = run(["git", "ls-files", "-z"], cwd=checkout).stdout
    assert files
    response = run(
        ["git", "check-attr", "-z", "--stdin", "filter"],
        cwd=checkout,
        input_text=files,
    ).stdout
    parts = response.split("\0")
    assert len(parts) % 3 == 1, parts
    managed = [
        parts[index]
        for index in range(0, len(parts) - 1, 3)
        if parts[index + 2] == "lfs"
    ]
    if managed:
        raise FixtureRecoveryError(
            f"LFS lock verification remains required for tracked paths: {managed}"
        )
    run(["git", "config", "lfs.sshTransfer", "never"], cwd=checkout)
    run(["git", "config", "lfs.locksverify", "false"], cwd=checkout)


def _publish_annotated_tag(
    slug: str, checkout: Path, root: Path, refname: str, object_sha: str
) -> None:
    operation_id = f"createGitTag:{refname}"
    journaled = _completed(root).get(operation_id)
    try:
        existing = _json_object(
            run(["gh", "api", f"repos/{slug}/git/tags/{object_sha}"]).stdout
        )
    except FixtureCommandError as error:
        if "HTTP 404" not in error.result.stderr:
            raise
        existing = None
    if existing is not None:
        if existing["sha"] != object_sha:
            raise FixtureRecoveryError(
                f"annotated tag object identity differs: {refname}"
            )
        return
    if journaled is not None:
        raise FixtureRecoveryError(
            f"journaled annotated tag object is absent from GitHub: {refname}"
        )
    text = run(["git", "cat-file", "-p", object_sha], cwd=checkout).stdout
    header, separator, message = text.partition("\n\n")
    assert separator, text
    metadata = dict(line.split(" ", 1) for line in header.splitlines())
    target_type = metadata["type"]
    assert target_type in {"commit", "tree"}, metadata
    tagger_name, timestamp, zone = metadata["tagger"].rsplit(" ", 2)
    name, email = tagger_name.split("<", 1)
    assert zone[0] in {"+", "-"} and len(zone) == 5, zone
    sign = 1 if zone[0] == "+" else -1
    offset = timezone(sign * timedelta(hours=int(zone[1:3]), minutes=int(zone[3:5])))
    tagger_date = datetime.fromtimestamp(int(timestamp), offset).isoformat()
    payload = {
        "tag": metadata["tag"],
        "message": message,
        "object": metadata["object"],
        "type": target_type,
        "tagger": {
            "name": name.strip(),
            "email": email.removesuffix(">"),
            "date": tagger_date,
        },
    }
    response = _json_object(
        run(
            ["gh", "api", "-X", "POST", f"repos/{slug}/git/tags", "--input", "-"],
            input_text=json.dumps(payload),
        ).stdout
    )
    if response["sha"] != object_sha:
        raise FixtureRecoveryError(
            f"annotated tag object differs after upload: {refname}; "
            f"local={object_sha}, remote={response}"
        )
    _remember(
        root,
        "createGitTag",
        operation_id,
        {
            refname: {
                "id": object_sha,
                "sha": object_sha,
                "tag": metadata["tag"],
                "type": target_type,
            }
        },
        _timing().api_seconds,
        _timing().pacing_seconds,
    )


def _create_missing_refs(slug: str, root: Path, missing: list[tuple[str, str]]) -> None:
    if not missing:
        return
    completed = _completed(root)
    for name, _sha in missing:
        if any(
            record.family == "createRef" and name in record.object_ids
            for record in completed.values()
        ):
            raise FixtureRecoveryError(f"journaled ref is absent from GitHub: {name}")
    repository_id = _repository_id(slug)
    for offset in range(0, len(missing), MUTATION_ALIAS_LIMIT):
        batch = missing[offset : offset + MUTATION_ALIAS_LIMIT]
        assert len(batch) <= MUTATION_ALIAS_LIMIT
        operation_id = _phase_operation_id(
            root, "createRef:required-refs-v1", "createRef"
        )
        fields = [
            f"r{index:03d}:createRef(input:{{repositoryId:{json.dumps(repository_id)},name:{json.dumps(name)},oid:{json.dumps(sha)}}}){{ref{{prefix name id target{{oid}}}}}}"
            for index, (name, sha) in enumerate(batch)
        ]
        query = "mutation WorkPackageRefs {" + " ".join(fields) + "}"
        assert len(fields) <= MUTATION_ALIAS_LIMIT
        assert len(fields) * 2 <= 500_000
        assert len(query.encode("utf-8")) < 120_000
        response = _graphql_response(query)
        elapsed = _timing().api_seconds
        created: dict[str, JsonObject] = {}
        data = response.get("data")
        for index, (name, sha) in enumerate(batch):
            if not isinstance(data, dict):
                break
            payload = data.get(f"r{index:03d}")
            if not isinstance(payload, dict):
                continue
            if "ref" not in payload or payload["ref"] is None:
                continue
            result = payload["ref"]
            assert isinstance(result, dict)
            target = result.get("target")
            if (
                not isinstance(result.get("id"), str)
                or not isinstance(target, dict)
                or target.get("oid") != sha
                or result.get("prefix") is None
                or result.get("name") is None
                or f"{result['prefix']}{result['name']}" != name
            ):
                continue
            created[name] = result
        if created:
            _remember(
                root,
                "createRef",
                operation_id,
                created,
                elapsed,
                _timing().pacing_seconds,
            )
        if len(created) != len(batch) or response.get("errors"):
            raise FixtureRecoveryError(
                f"ref creation returned failed or invalid aliases; "
                f"persisted {len(created)} valid IDs: {response}"
            )


def _verify_required_refs(slug: str, checkout: Path, root: Path) -> None:
    _assert_origin(slug, checkout)
    local = _refs(
        run(
            [
                "git",
                "for-each-ref",
                "--format=%(objectname)%09%(refname)",
                "refs/heads",
                "refs/tags",
            ],
            cwd=checkout,
        ).stdout
    )
    expected = {
        "refs/heads/main",
        "refs/heads/feature/work-package",
        "refs/heads/shared/work-package-ref",
        "refs/heads/ambiguous/work-package-ref",
        "refs/heads/shared/annotated-work-package-ref",
        "refs/heads/ambiguous/annotated-work-package-ref",
        "refs/heads/pull-request-source",
        "refs/tags/work-package-v1",
        "refs/tags/shared/work-package-ref",
        "refs/tags/ambiguous/work-package-ref",
        "refs/tags/shared/annotated-work-package-ref",
        "refs/tags/ambiguous/annotated-work-package-ref",
        "refs/tags/lightweight-tree-tag",
        "refs/tags/annotated-tree-tag",
    }
    if set(local) != expected:
        raise FixtureRecoveryError(
            f"required local refs differ: missing={sorted(expected - set(local))}, "
            f"unexpected={sorted(set(local) - expected)}"
        )
    remote = _refs(
        run(
            ["git", "ls-remote", "--refs", "--heads", "--tags", "origin"], cwd=checkout
        ).stdout
    )
    unexpected_remote = set(remote) - expected
    if unexpected_remote:
        raise FixtureRecoveryError(
            f"unexpected remote refs: {sorted(unexpected_remote)}"
        )
    changed = {
        name
        for name in expected
        if name != "refs/heads/main" and name in remote and remote[name] != local[name]
    }
    if changed:
        raise FixtureRecoveryError(
            f"remote ref object IDs differ from preserved local refs: {sorted(changed)}"
        )
    head_updates = [
        name
        for name in (
            "refs/heads/main",
            "refs/heads/feature/work-package",
            "refs/heads/pull-request-source",
        )
        if remote.get(name) != local[name]
    ]
    if head_updates:
        run(["git", "push", "origin", *head_updates], cwd=checkout)
        remote = _refs(
            run(
                ["git", "ls-remote", "--refs", "--heads", "--tags", "origin"],
                cwd=checkout,
            ).stdout
        )
    for name in (
        "refs/tags/shared/annotated-work-package-ref",
        "refs/tags/ambiguous/annotated-work-package-ref",
        "refs/tags/annotated-tree-tag",
    ):
        if name not in remote:
            _publish_annotated_tag(slug, checkout, root, name, local[name])
    missing = sorted(expected - set(remote))
    _create_missing_refs(slug, root, [(name, local[name]) for name in missing])
    remote = _refs(
        run(
            ["git", "ls-remote", "--refs", "--heads", "--tags", "origin"], cwd=checkout
        ).stdout
    )
    if set(remote) != expected:
        raise FixtureRecoveryError(
            f"published ref set differs: missing={sorted(expected - set(remote))}, "
            f"unexpected={sorted(set(remote) - expected)}"
        )
    for name in sorted(expected):
        if remote.get(name) != local[name]:
            raise FixtureRecoveryError(
                f"required ref is unpublished or changed: {name}; "
                f"local={local[name]}, remote={remote.get(name)}"
            )


def _parent_number(slug: str, number: int) -> int | None:
    value = run(
        [
            "gh",
            "issue",
            "view",
            str(number),
            "--repo",
            slug,
            "--json",
            "parent",
            "--jq",
            ".parent.number // empty",
        ]
    ).stdout.strip()
    return None if value == "" else int(value)


def attach(slug: str, parent: int, child: int, root: Path) -> None:
    operation_id = f"addSubIssue:{parent}->{child}"
    completed = _completed(root).get(operation_id)
    if _parent_number(slug, child) == parent:
        if completed is not None:
            saved = _objects(completed)["m000"]
            if saved["id"] != _node_id(slug, child) or saved["number"] != child:
                raise FixtureRecoveryError(
                    f"journaled parent link identity changed: {operation_id}"
                )
        return
    if completed is not None:
        raise FixtureRecoveryError(
            f"journaled parent link is absent or different: {operation_id}"
        )
    result = _batch_graphql(
        slug,
        root,
        "addSubIssue",
        {
            "issueId": str(_live_issue(slug, parent, root)["id"]),
            "subIssueId": str(_live_issue(slug, child, root)["id"]),
        },
        operation_id,
    )
    assert result["number"] == child, {
        "parent": parent,
        "child": child,
        "result": result,
    }
    root.joinpath("attached.txt").write_text(f"{parent} -> {child}\n", encoding="utf-8")


def attach_pairs(slug: str, root: Path, specifications: list[tuple[int, int]]) -> None:
    prefix = "addSubIssue:fixture-parents-v1"
    completed = _completed(root)
    records = [record for key, record in completed.items() if key.startswith(prefix)]
    missing: list[tuple[str, int, int]] = []
    for index, (parent, child) in enumerate(specifications):
        label = str(index)
        saved_versions = [
            objects[label]
            for record in records
            if label in (objects := _objects(record))
        ]
        legacy = completed.get(f"addSubIssue:{parent}->{child}")
        if legacy is not None:
            saved_versions.extend(_objects(legacy).values())
        current_parent = _parent_number(slug, child)
        if current_parent == parent:
            if any(
                saved["id"] != _live_issue(slug, child, root)["id"]
                for saved in saved_versions
            ):
                raise FixtureRecoveryError(
                    f"journaled parent identity changed for {parent}->{child}"
                )
            continue
        if saved_versions:
            raise FixtureRecoveryError(
                f"journaled parent link is absent or different for {parent}->{child}"
            )
        missing.append((label, parent, child))
    serial = len(records)
    for offset in range(0, len(missing), 2):
        batch = missing[offset : offset + 2]
        operation_id = f"{prefix}-{serial:03d}"
        assert operation_id not in completed
        serial += 1
        fields = [
            f"p{index:03d}:addSubIssue(input:{{issueId:{json.dumps(str(_live_issue(slug, parent, root)['id']))},subIssueId:{json.dumps(str(_live_issue(slug, child, root)['id']))}}}){{subIssue{{number id}}}}"
            for index, (_label, parent, child) in enumerate(batch)
        ]
        query = "mutation WorkPackageParents {" + " ".join(fields) + "}"
        assert len(fields) * 2 <= 500_000
        response = _graphql_response(query)
        elapsed = _timing().api_seconds
        data = response.get("data")
        created: dict[str, JsonObject] = {}
        for index, (label, parent, child) in enumerate(batch):
            if not isinstance(data, dict):
                break
            node = data.get(f"p{index:03d}")
            if not isinstance(node, dict):
                continue
            result = _response_for_family("addSubIssue", node)
            if result["number"] == child:
                created[label] = result
        if created:
            _remember(
                root,
                "addSubIssue",
                operation_id,
                created,
                elapsed,
                _timing().pacing_seconds,
            )
        if len(created) != len(batch) or response.get("errors"):
            raise FixtureRecoveryError(
                f"parent-link creation returned invalid aliases: {response}"
            )
    for parent, child in specifications:
        root.joinpath("attached.txt").write_text(
            f"{parent} -> {child}\n", encoding="utf-8"
        )


def managed(
    original: str = "ORIGINAL-CONTRACT-EXACT",
    requirements: str = "REQUIREMENTS-EXACT",
    plan: str = "PLAN-EXACT",
    tasks: str = "TASKS-EXACT",
) -> str:
    return (
        "<!-- itree:original-contract:start -->\n"
        f"{original}\n"
        "<!-- itree:original-contract:end -->\n"
        "<!-- itree:requirements:start -->\n"
        f"{requirements}\n"
        "<!-- itree:requirements:end -->\n"
        "<!-- itree:plan:start -->\n"
        f"{plan}\n"
        "<!-- itree:plan:end -->\n"
        "<!-- itree:tasks:start -->\n"
        f"{tasks}\n"
        "<!-- itree:tasks:end -->\n"
    )


def _external_document(url: str) -> str:
    with urllib.request.urlopen(url, timeout=60) as response:
        payload: bytes = response.read()
    return payload.decode("utf-8")


def create(root: Path, output: Path) -> None:
    started = time.perf_counter()
    root.mkdir(parents=True, exist_ok=False)
    checkout = root / "repo"
    owner = run(["gh", "api", "user", "--jq", ".login"]).stdout.strip()
    slug = f"{owner}/itree-work-package-{os.getpid()}-{time.time_ns()}"
    run(fixture_repo_create_args(slug))
    verify_fixture_marker(
        slug, run(["gh", "repo", "view", slug, "--json", "nameWithOwner,description"]).stdout,
    )
    run(["gh", "repo", "clone", slug, str(checkout)])
    run(["git", "symbolic-ref", "HEAD", "refs/heads/main"], cwd=checkout)
    run(["git", "config", "user.name", "itree acceptance"], cwd=checkout)
    run(["git", "config", "user.email", "dzackgarza@gmail.com"], cwd=checkout)
    for relative in (".specify/memory", "src/itree", "docs"):
        checkout.joinpath(relative).mkdir(parents=True, exist_ok=True)
    files = {
        "AGENTS.md": "Fixture agent rules: ORIGINAL-RULE-TEXT.\n",
        "INTENT.md": "Fixture intent: INTENT-GOAL-TEXT.\n",
        "CONTRIBUTING.md": "Fixture contribution rules: CONTRIBUTION-RULE-TEXT.\n",
        ".specify/memory/constitution.md": "Fixture constitution: CONSTITUTION-GOAL-TEXT.\n",
        "src/itree/WORKFLOWS.md": "Fixture workflow: ORGANIZATION-MODEL-TEXT.\n",
        "docs/primary.md": "Pinned source content: BEFORE-BRANCH-EDIT.\n",
        "docs/recursive.md": "ANCESTOR-ONLY-CITATION-MUST-NOT-BE-FETCHED\n",
        "docs/nested.md": "Fetched source includes one nested pointer: https://httpbin.org/status/418\n",
        "docs/missing-utf8.txt": "placeholder\n",
        "justfile": "test-commit:\n    @git diff --check --cached\n\ntest-push:\n    @git diff --check\n",
    }
    for relative, text in files.items():
        checkout.joinpath(relative).write_text(text, encoding="utf-8")
    large_text = "".join(
        f"LARGE-TEXT-{index:06d}-ABCDEFGHIJKLMNOPQRSTUVWXYZ\n" for index in range(40000)
    )
    assert len(large_text.encode("utf-8")) > 1_048_576
    checkout.joinpath("docs/large.md").write_text(large_text, encoding="utf-8")
    checkout.joinpath("docs/binary.dat").write_bytes(bytes((0, 1, 2, 255, 0, 128)))
    checkout.joinpath("docs/invalid.txt").write_bytes(b"invalid-text:\xff\xfe\n")
    checkout.joinpath("docs/image.png").write_bytes(
        base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
        )
    )
    run(["git", "add", "."], cwd=checkout)
    run(["git", "commit", "-m", "Create work-package fixture"], cwd=checkout)
    _configure_lfs_policy(checkout)
    run(["git", "push", "-u", "origin", "main"], cwd=checkout)
    pinned = run(["git", "rev-parse", "HEAD"], cwd=checkout).stdout.strip()
    checkout.joinpath("docs/primary.md").write_text(
        "Changed source content: AFTER-BRANCH-EDIT.\n", encoding="utf-8"
    )
    run(["git", "add", "docs/primary.md"], cwd=checkout)
    run(["git", "commit", "-m", "Change the unpinned source"], cwd=checkout)

    run(
        [
            "git",
            "-c",
            "protocol.file.allow=always",
            "submodule",
            "add",
            "https://github.com/github/spec-kit",
            "vendor/submodule",
        ],
        cwd=checkout,
    )
    run(
        [
            "git",
            "-C",
            "vendor/submodule",
            "checkout",
            "a4d571229e164e440f8950cac034607bae7b7518",
        ],
        cwd=checkout,
    )
    run(["git", "add", ".gitmodules", "vendor/submodule"], cwd=checkout)
    run(["git", "commit", "-m", "Add a real submodule content case"], cwd=checkout)

    run(["git", "checkout", "-b", "feature/work-package"], cwd=checkout)
    run(
        [
            "git",
            "commit",
            "--allow-empty",
            "-m",
            "Create slash-containing source branch",
        ],
        cwd=checkout,
    )

    run(["git", "tag", "work-package-v1"], cwd=checkout)

    run(["git", "checkout", "main"], cwd=checkout)
    run(["git", "branch", "shared/work-package-ref"], cwd=checkout)
    run(["git", "tag", "shared/work-package-ref"], cwd=checkout)

    run(["git", "branch", "ambiguous/work-package-ref", pinned], cwd=checkout)
    run(["git", "tag", "ambiguous/work-package-ref", "HEAD"], cwd=checkout)

    run(["git", "branch", "shared/annotated-work-package-ref"], cwd=checkout)
    run(
        [
            "git",
            "tag",
            "-a",
            "shared/annotated-work-package-ref",
            "-m",
            "Same commit annotated tag",
        ],
        cwd=checkout,
    )

    run(["git", "branch", "ambiguous/annotated-work-package-ref", pinned], cwd=checkout)
    run(
        [
            "git",
            "tag",
            "-a",
            "ambiguous/annotated-work-package-ref",
            "HEAD",
            "-m",
            "Different commit annotated tag",
        ],
        cwd=checkout,
    )

    tree_sha = run(["git", "rev-parse", "HEAD^{tree}"], cwd=checkout).stdout.strip()
    run(["git", "tag", "lightweight-tree-tag", tree_sha], cwd=checkout)
    run(
        [
            "git",
            "tag",
            "-a",
            "annotated-tree-tag",
            tree_sha,
            "-m",
            "Annotated tree tag",
        ],
        cwd=checkout,
    )

    run(["git", "checkout", "-b", "pull-request-source"], cwd=checkout)
    checkout.joinpath("docs/pull-request.md").write_text(
        "Real pull request content.\n", encoding="utf-8"
    )
    run(["git", "add", "docs/pull-request.md"], cwd=checkout)
    run(["git", "commit", "-m", "Create a real pull request"], cwd=checkout)
    run(["git", "checkout", "main"], cwd=checkout)
    _verify_required_refs(slug, checkout, root)
    head = _assert_default_main(slug, checkout)
    _issue_catalogs[(slug, root)] = []
    with ThreadPoolExecutor(max_workers=3) as external_executor:
        state = complete_fixture_objects(
            slug, root, checkout, pinned, head, large_text, started, external_executor
        )
    output.write_text(
        json.dumps(state.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def resume(slug: str, root: Path, output: Path) -> None:
    started = time.perf_counter()
    root.mkdir(parents=True, exist_ok=True)
    checkout = root / "repo"
    assert checkout.joinpath(".git").exists(), (
        f"preserved checkout is not a git repository: {checkout}"
    )
    remote = json.loads(
        run(["gh", "repo", "view", slug, "--json", "nameWithOwner,createdAt"]).stdout
    )
    assert remote["nameWithOwner"].casefold() == slug.casefold(), {
        "expected": slug,
        "found": remote,
    }
    pinned = run(
        ["git", "rev-list", "--max-parents=0", "HEAD"], cwd=checkout
    ).stdout.strip()
    run(["git", "checkout", "main"], cwd=checkout)
    _verify_required_refs(slug, checkout, root)
    head = _assert_default_main(slug, checkout)
    previous = (
        FixtureState.model_validate_json(output.read_text(encoding="utf-8"))
        if output.exists()
        else None
    )
    with ThreadPoolExecutor(max_workers=3) as external_executor:
        recovered = complete_fixture_objects(
            slug,
            root,
            checkout,
            pinned,
            head,
            checkout.joinpath("docs/large.md").read_text(encoding="utf-8"),
            started,
            external_executor,
        )
    if previous is not None:
        previous_values = previous.model_dump(mode="json")
        recovered_values = recovered.model_dump(mode="json")
        previous_values.pop("setup_elapsed_seconds")
        recovered_values.pop("setup_elapsed_seconds")
        if previous_values != recovered_values:
            raise FixtureRecoveryError(
                "recovered live state differs from persisted fixture identity or content; "
                "inspect the difference instead of overwriting persisted object IDs"
            )
    state = recovered.model_copy(
        update={"setup_elapsed_seconds": time.perf_counter() - started}
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(state.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    selected = state.selected
    run(
        [
            "gh",
            "issue",
            "view",
            str(selected),
            "--repo",
            slug,
            "--json",
            "number,body,title",
        ]
    )
    run(
        [
            "gh",
            "issue",
            "view",
            str(state.pagination),
            "--repo",
            slug,
            "--json",
            "number,body,title",
        ]
    )
    print(str(output))


def complete_fixture_objects(
    slug: str,
    root: Path,
    checkout: Path,
    pinned: str,
    head: str,
    large_text: str,
    started: float,
    external_executor: ThreadPoolExecutor,
) -> FixtureState:
    markdown_url = f"https://raw.githubusercontent.com/dzackgarza/itree/{PIN}/README.md"
    plain_url = (
        f"https://raw.githubusercontent.com/dzackgarza/itree/{PIN}/pyproject.toml"
    )
    html_url = "https://httpbin.org/html"
    external_futures: dict[str, Future[str]] = {
        name: external_executor.submit(_external_document, url)
        for name, url in (
            ("markdown", markdown_url),
            ("plain", plain_url),
            ("html", html_url),
        )
    }
    pull_number, _pull_url = create_pull_request(slug, root)
    run(["git", "checkout", "main"], cwd=checkout)

    roadmap_body = "ROADMAP-BODY-CONTRACT-EXACT\n"
    selected_body = managed(
        original=f"ORIGINAL-CONTRACT-EXACT\nPinned primary: https://github.com/{slug}/blob/{pinned}/docs/primary.md"
    )
    malformed_bodies = {
        "duplicate": managed()
        + "<!-- itree:tasks:start -->\nDUPLICATE\n<!-- itree:tasks:end -->\n",
        "nested": "<!-- itree:original-contract:start -->\n<!-- itree:requirements:start -->\nNESTED\n<!-- itree:original-contract:end -->\n<!-- itree:requirements:end -->\n<!-- itree:plan:start -->\nP\n<!-- itree:plan:end -->\n<!-- itree:tasks:start -->\nT\n<!-- itree:tasks:end -->\n",
        "unknown": "<!-- itree:unknown:start -->\nUNKNOWN\n<!-- itree:unknown:end -->\n",
        "partial": "<!-- itree:original-contract:start -->\nO\n<!-- itree:original-contract:end -->\n<!-- itree:requirements:start -->\nR\n<!-- itree:requirements:end -->\n",
        "reordered": "<!-- itree:requirements:start -->\nR\n<!-- itree:requirements:end -->\n<!-- itree:original-contract:start -->\nO\n<!-- itree:original-contract:end -->\n<!-- itree:plan:start -->\nP\n<!-- itree:plan:end -->\n<!-- itree:tasks:start -->\nT\n<!-- itree:tasks:end -->\n",
        "unterminated": "<!-- itree:original-contract:start -->\nUNTERMINATED\n",
    }
    fenced_body = "LEGACY-FENCED-BODY\n```text\n" + managed() + "```\n"
    legacy_body = "LEGACY-ZERO-MARKER-BODY-EXACT\n"
    cycle_a_body = "CYCLE-A-READABLE-BODY\n"
    cycle_b_body = "CYCLE-B-READABLE-BODY\n"
    specifications = [
        ("Roadmap: Work package acceptance", roadmap_body),
        ("Work package acceptance unit", selected_body),
        ("Cited issue source", "CITED-ISSUE-BODY-EXACT\n"),
        (
            "Citation transport edges",
            f"Shared source: https://github.com/{slug}/blob/shared/work-package-ref/docs/primary.md\n",
        ),
        ("Pagination acceptance", "LEGACY-PAGINATION-BODY-EXACT\n"),
        *(
            (f"Malformed {name}", f"MALFORMED-{name.upper()}-SELECTED-BODY\n" + body)
            for name, body in malformed_bodies.items()
        ),
        ("Fence-shielded markers", fenced_body),
        ("Legacy zero-marker body", legacy_body),
        ("Cycle A", cycle_a_body),
        ("Cycle B", cycle_b_body),
    ]
    create_issue_family(slug, root, specifications)
    assert len(specifications) == 15

    roadmap = issue(
        slug,
        "Roadmap: Work package acceptance",
        roadmap_body,
        root,
        self_referential=True,
    )
    recursive_url = f"https://github.com/{slug}/blob/{pinned}/docs/recursive.md"

    selected = issue(
        slug,
        "Work package acceptance unit",
        selected_body,
        root,
        self_referential=True,
    )
    selected_body += f"Selected issue self-citation: https://github.com/{slug}/issues/{selected}\nParent citation: https://github.com/{slug}/issues/{roadmap}\n"
    roadmap_body += (
        f"Roadmap self-citation: https://github.com/{slug}/issues/{roadmap}\n"
    )
    ensure_issue_body(slug, selected, selected_body, root)
    ensure_issue_body(slug, roadmap, roadmap_body, root)
    cycle_a = issue(slug, "Cycle A", cycle_a_body, root)
    cycle_b = issue(slug, "Cycle B", cycle_b_body, root)
    attach_pairs(slug, root, [(roadmap, selected), (cycle_b, cycle_a)])
    cited = issue(slug, "Cited issue source", "CITED-ISSUE-BODY-EXACT\n", root)
    pagination = issue(
        slug, "Pagination acceptance", "LEGACY-PAGINATION-BODY-EXACT\n", root
    )
    executor = ThreadPoolExecutor(max_workers=1)
    ordered_future = _comment_task(
        executor,
        lambda: add_ordered_comments(
            slug,
            pagination,
            [f"COMMENT-{index:03d}-BODY-EXACT\n" for index in range(101)],
            root,
        ),
        "ordered pagination comments",
    )
    phase_future = _comment_task(
        executor,
        lambda: add_comment_phase(
            slug,
            root,
            "addComment:fixture-intro-v1",
            [
                (roadmap, "ROADMAP-COMMENT-DECISION-EXACT\n"),
                (roadmap, f"Ancestor-only citation: {recursive_url}\n"),
                (selected, "BINDING-PRIOR-DECISION-EXACT\n"),
                (
                    selected,
                    "CORRECTIVE-DECISION-EXACT; the binding comment remains binding history.\n",
                ),
                (selected, "OPEN-VERIFICATION-FINDING-EXACT\n"),
                (cited, "CITED-COMMENT-BODY-EXACT\n"),
            ],
        ),
        "independent subject comments",
    )
    _comment_result(executor, ordered_future, "ordered pagination comments")
    phase = _comment_result(executor, phase_future, "independent subject comments")
    roadmap_comment = _phase_comment(phase, roadmap, "ROADMAP-COMMENT-DECISION-EXACT\n")
    roadmap_comment_id = _number(roadmap_comment["databaseId"])
    roadmap_comment_url = str(roadmap_comment["url"])
    binding_comment = _phase_comment(phase, selected, "BINDING-PRIOR-DECISION-EXACT\n")
    binding_id = _number(binding_comment["databaseId"])
    binding_url = str(binding_comment["url"])
    cited_comment = _phase_comment(phase, cited, "CITED-COMMENT-BODY-EXACT\n")
    cited_comment_id = _number(cited_comment["databaseId"])
    cited_comment_url = str(cited_comment["url"])
    citation_edge = issue(
        slug,
        "Citation transport edges",
        f"Shared source: https://github.com/{slug}/blob/shared/work-package-ref/docs/primary.md\n",
        root,
    )

    external_text = {
        name: external_futures[name].result() for name in ("markdown", "plain", "html")
    }

    missing_external = "https://httpbin.org/status/404"
    redirect_url = "https://httpbin.org/redirect-to?" + urllib.parse.urlencode(
        {"url": missing_external, "status_code": "302"}
    )
    invalid_external = "https://httpbin.org/response-headers?" + urllib.parse.urlencode(
        {"Content-Type": "text/plain; charset=iso-8859-1"}
    )
    source_urls = {
        "markdown": markdown_url,
        "markdown_alias": markdown_url.replace(
            "raw.githubusercontent.com", "RAW.GITHUBUSERCONTENT.COM:443"
        ),
        "plain": plain_url,
        "plain_query": plain_url + "?download=1",
        "plain_fragment": plain_url + "?download=1#part-a",
        "plain_other_fragment": plain_url + "?download=1#part-b",
        "html": html_url,
        "inaccessible_external": missing_external,
        "redirect_failed": redirect_url,
        "invalid_external": invalid_external,
        "binary_external": "https://httpbin.org/bytes/32?seed=6501",
        "media_external": "https://httpbin.org/image/png",
        "pinned_blob": f"https://github.com/{slug}/blob/{pinned}/docs/primary.md",
        "main_blob": f"https://github.com/{slug}/blob/main/docs/primary.md",
        "slash_branch": f"https://github.com/{slug}/blob/feature/work-package/docs/primary.md",
        "slash_tag": f"https://github.com/{slug}/blob/work-package-v1/docs/primary.md",
        "shared": f"https://github.com/{slug}/blob/shared/work-package-ref/docs/primary.md",
        "shared_annotated": f"https://github.com/{slug}/blob/shared/annotated-work-package-ref/docs/primary.md",
        "lightweight_tree": f"https://github.com/{slug}/blob/lightweight-tree-tag/docs/primary.md",
        "annotated_tree": f"https://github.com/{slug}/blob/annotated-tree-tag/docs/primary.md",
        "ambiguous_annotated": f"https://github.com/{slug}/blob/ambiguous/annotated-work-package-ref/docs/primary.md",
        "ambiguous": f"https://github.com/{slug}/blob/ambiguous/work-package-ref/docs/primary.md",
        "unknown": f"https://github.com/{slug}/blob/unknown/work-package-ref/docs/primary.md",
        "not_found": f"https://github.com/{slug}/blob/{pinned}/docs/does-not-exist.md",
        "missing_commit": f"https://github.com/{slug}/blob/{'0' * 40}/docs/primary.md",
        "binary_blob": f"https://github.com/{slug}/blob/{pinned}/docs/binary.dat",
        "invalid_blob": f"https://github.com/{slug}/blob/{pinned}/docs/invalid.txt",
        "large_text": f"https://github.com/{slug}/blob/{head}/docs/large.md",
        "nested_source": f"https://github.com/{slug}/blob/{head}/docs/nested.md",
        "nested_target": "https://httpbin.org/status/418",
        "submodule": f"https://github.com/{slug}/blob/{head}/vendor/submodule",
        "directory": f"https://github.com/{slug}/tree/{pinned}/docs",
        "blob_directory": f"https://github.com/{slug}/blob/{pinned}/docs",
        "pull": f"https://github.com/{slug}/pull/999",
        "pull_issue": f"https://github.com/{slug}/issues/{pull_number}",
        "cited_issue": f"https://github.com/{slug}/issues/{cited}",
        "cited_issue_empty_query": f"https://github.com/{slug}/issues/{cited}?",
        "cited_issue_empty_fragment": f"https://github.com/{slug}/issues/{cited}#",
        "selected_issue": f"https://github.com/{slug}/issues/{selected}",
        "roadmap_issue": f"https://github.com/{slug}/issues/{roadmap}",
        "binding_self": binding_url,
        "roadmap_comment": roadmap_comment_url,
        "cited_comment": cited_comment_url,
        "cited_comment_subanchor": cited_comment_url + "#work-package-type-model",
        "malformed_comment_anchor": f"https://github.com/{slug}/issues/{cited}#issuecomment-not-a-number",
        "recursive": recursive_url,
    }
    citation_lines = [
        f"External Markdown: [{markdown_url}]({markdown_url}). Alias: {source_urls['markdown_alias']}",
        f"External plain: {source_urls['plain_query']} and {source_urls['plain_fragment']} plus {source_urls['plain_other_fragment']}",
        f"External HTML: <{html_url}>",
        f"External inaccessible: {missing_external}",
        f"Failed redirect: {redirect_url}",
        f"External invalid encoding: {invalid_external}",
        f"External binary: {source_urls['binary_external']}",
        f"External media: {source_urls['media_external']}",
        f"Main blob: {source_urls['main_blob']}",
        f"Slash branch: {source_urls['slash_branch']}",
        f"Slash tag: {source_urls['slash_tag']}",
        f"Shared same commit: {source_urls['shared']}",
        f"Shared annotated same commit: {source_urls['shared_annotated']}",
        f"Ambiguous annotated different commit: {source_urls['ambiguous_annotated']}",
        f"Ambiguous different commit: {source_urls['ambiguous']}",
        f"Unknown ref: {source_urls['unknown']}",
        f"Missing file: {source_urls['not_found']}",
        f"Missing full-SHA commit: {source_urls['missing_commit']}",
        f"Binary blob: {source_urls['binary_blob']}",
        f"Invalid blob: {source_urls['invalid_blob']}",
        f"Large encoding-none text: {source_urls['large_text']}",
        f"Nested source: {source_urls['nested_source']}",
        f"Submodule: {source_urls['submodule']}",
        f"Directory: {source_urls['directory']}",
        f"Blob directory: {source_urls['blob_directory']}",
        f"Pull request: {source_urls['pull']}",
        f"Pull request through issues: {source_urls['pull_issue']}",
        f"Cited issue: {source_urls['cited_issue']}",
        f"Cited comment: {cited_comment_url}",
        f"Cited comment with subanchor: {source_urls['cited_comment_subanchor']}",
        f"Malformed issuecomment anchor: {source_urls['malformed_comment_anchor']}",
        f"Empty query: {source_urls['cited_issue_empty_query']}",
        f"Empty fragment: {source_urls['cited_issue_empty_fragment']}",
        f"Selected comment self: {source_urls['binding_self']}",
        f"Roadmap comment citation: {source_urls['roadmap_comment']}",
        f"Lightweight tree tag: {source_urls['lightweight_tree']}",
        f"Annotated tree tag: {source_urls['annotated_tree']}",
    ]
    tail_comments = [(selected, "\n\n".join(citation_lines) + "\n")]

    tail_comments.append((selected, f"Bare sibling reference: #{pagination}\n"))

    malformed: dict[str, int] = {}
    malformed_text: dict[str, str] = {}
    for name, body in malformed_bodies.items():
        distinctive = f"MALFORMED-{name.upper()}-SELECTED-BODY\n" + body
        malformed[name] = issue(slug, f"Malformed {name}", distinctive, root)
        malformed_text[name] = distinctive
        tail_comments.append((malformed[name], f"MALFORMED-{name.upper()}-COMMENT\n"))
    fenced_body = "LEGACY-FENCED-BODY\n```text\n" + managed() + "```\n"
    fenced = issue(slug, "Fence-shielded markers", fenced_body, root)
    tail_comments.append((fenced, "FENCED-COMMENT-EXACT\n"))
    legacy_body = "LEGACY-ZERO-MARKER-BODY-EXACT\n"
    legacy = issue(slug, "Legacy zero-marker body", legacy_body, root)
    tail_comments.append((legacy, "LEGACY-COMMENT-EXACT\n"))

    cycle_a_body = "CYCLE-A-READABLE-BODY\n"
    cycle_b_body = "CYCLE-B-READABLE-BODY\n"
    cycle_a = issue(slug, "Cycle A", cycle_a_body, root)
    cycle_b = issue(slug, "Cycle B", cycle_b_body, root)
    tail_comments.extend(
        (
            (cycle_a, "CYCLE-A-READABLE-COMMENT\n"),
            (cycle_b, "CYCLE-B-READABLE-COMMENT\n"),
        )
    )
    tail_future = _comment_task(
        executor,
        lambda: add_comment_phase(
            slug, root, "addComment:fixture-tail-v1", tail_comments
        ),
        "independent tail comments",
    )
    pagination_comments, pagination_ids = _comment_result(
        executor, ordered_future, "ordered pagination comments"
    )
    _comment_result(executor, tail_future, "independent tail comments")
    executor.shutdown(wait=True, cancel_futures=True)

    real_gh = shutil.which("gh")
    assert real_gh is not None
    cycle_gh = root / "cycle-gh.py"
    cycle_family_response = {
        "data": {
            "repository": {
                "issue": {
                    "number": cycle_b,
                    "databaseId": cycle_b,
                    "title": "Cycle B",
                    "state": "OPEN",
                    "stateReason": None,
                    "body": "CYCLE-B-READABLE-BODY\n",
                    "url": f"https://github.com/{slug}/issues/{cycle_b}",
                    "milestone": None,
                    "labels": {"nodes": []},
                    "parent": {
                        "number": cycle_a,
                        "repository": {"nameWithOwner": slug},
                    },
                    "comments": {
                        "nodes": [
                            {
                                "databaseId": 1,
                                "body": "CYCLE-B-READABLE-COMMENT\n",
                                "author": {"login": "itree-fixture"},
                                "createdAt": "2026-01-01T00:00:00Z",
                                "updatedAt": "2026-01-01T00:00:00Z",
                                "url": f"https://github.com/{slug}/issues/{cycle_b}#issuecomment-1",
                            }
                        ],
                        "pageInfo": {"hasNextPage": False, "endCursor": None},
                    },
                }
            }
        }
    }
    cycle_gh.write_text(
        "#!/usr/bin/env python3\nimport json, os, sys\n"
        f"if 'graphql' in sys.argv and '-F' in sys.argv and 'number={cycle_b}' in sys.argv:\n"
        f"    print({json.dumps(json.dumps(cycle_family_response))})\n"
        "else:\n"
        f"    os.execv({real_gh!r}, [{real_gh!r}, *sys.argv[1:]])\n",
        encoding="utf-8",
    )
    cycle_gh.chmod(0o755)
    fail_comments_gh = root / "fail-comments-gh.py"
    fail_comments_gh.write_text(
        "#!/usr/bin/env python3\nimport os, sys\n"
        f"if 'graphql' in sys.argv and 'number={selected}' in sys.argv and any('comments(first: 100' in argument for argument in sys.argv):\n"
        "    sys.stderr.write('FIXTURE-REQUIRED-COMMENT-READ-FAILURE\\n')\n"
        "    sys.exit(1)\n"
        "else:\n"
        f"    os.execv({real_gh!r}, [{real_gh!r}, *sys.argv[1:]])\n",
        encoding="utf-8",
    )
    fail_comments_gh.chmod(0o755)
    assertion_gh = root / "assertion-gh.py"
    assertion_gh.write_text(
        "#!/usr/bin/env python3\nimport os, sys\n"
        "if 'graphql' in sys.argv:\n"
        '    print(\'{"data": null, "errors": [{"message": "FIXTURE-GRAPHQL-INVARIANT"}]}\')\n'
        "else:\n"
        f"    os.execv({real_gh!r}, [{real_gh!r}, *sys.argv[1:]])\n",
        encoding="utf-8",
    )
    assertion_gh.chmod(0o755)
    citation_runtime_gh = root / "citation-runtime-gh.py"
    citation_runtime_gh.write_text(
        "#!/usr/bin/env python3\nimport os, sys, time\n"
        "if any('git/matching-refs' in argument for argument in sys.argv):\n"
        "    time.sleep(35)\n"
        "else:\n"
        f"    os.execv({real_gh!r}, [{real_gh!r}, *sys.argv[1:]])\n",
        encoding="utf-8",
    )
    citation_runtime_gh.chmod(0o755)
    citation_shape_gh = root / "citation-shape-gh.py"
    citation_shape_gh.write_text(
        "#!/usr/bin/env python3\nimport os, sys\n"
        "if any('git/matching-refs' in argument for argument in sys.argv):\n"
        '    print(\'{"message": "CITATION-MALFORMED-REF-PAGE"}\')\n'
        "else:\n"
        f"    os.execv({real_gh!r}, [{real_gh!r}, *sys.argv[1:]])\n",
        encoding="utf-8",
    )
    citation_shape_gh.chmod(0o755)
    content_shape_gh = root / "content-shape-gh.py"
    content_shape_gh.write_text(
        "#!/usr/bin/env python3\nimport os, sys\n"
        "if any('/contents/docs/large.md' in argument for argument in sys.argv):\n"
        '    print(\'{"type": "file", "path": "docs/large.md", "sha": "0000000000000000000000000000000000000000"}\')\n'
        "else:\n"
        f"    os.execv({real_gh!r}, [{real_gh!r}, *sys.argv[1:]])\n",
        encoding="utf-8",
    )
    content_shape_gh.chmod(0o755)
    malformed_issue_gh = root / "malformed-issue-gh.py"
    malformed_issue_gh.write_text(
        "#!/usr/bin/env python3\nimport os, sys\n"
        f"if 'graphql' in sys.argv and ('number={selected}' in sys.argv or any(argument.startswith(('after=', 'endCursor=')) and argument not in {{'after=', 'endCursor='}} for argument in sys.argv)):\n"
        "    print('{not-json')\n"
        "else:\n"
        f"    os.execv({real_gh!r}, [{real_gh!r}, *sys.argv[1:]])\n",
        encoding="utf-8",
    )
    malformed_issue_gh.chmod(0o755)
    governing_shape_gh = root / "governing-shape-gh.py"
    malformed_governing_response = {
        "data": {
            "repository": {
                "defaultBranchRef": {"name": "main", "target": {"oid": head}},
                "d000": {
                    "__typename": "Blob",
                    "oid": head,
                    "isTruncated": False,
                },
            }
        }
    }
    governing_shape_gh.write_text(
        "#!/usr/bin/env python3\nimport os, sys\n"
        "if any('WorkPackageGoverningDocuments' in argument for argument in sys.argv):\n"
        f"    print({json.dumps(json.dumps(malformed_governing_response))})\n"
        "else:\n"
        f"    os.execv({real_gh!r}, [{real_gh!r}, *sys.argv[1:]])\n",
        encoding="utf-8",
    )
    governing_shape_gh.chmod(0o755)
    base64_error_gh = root / "base64-error-gh.py"
    invalid_governing_text_response = {
        "data": {
            "repository": {
                "defaultBranchRef": {"name": "main", "target": {"oid": head}},
                "d000": {
                    "__typename": "Blob",
                    "oid": head,
                    "text": None,
                    "isTruncated": False,
                },
            }
        }
    }
    base64_error_gh.write_text(
        "#!/usr/bin/env python3\nimport os, sys\n"
        "if any('WorkPackageGoverningDocuments' in argument for argument in sys.argv):\n"
        f"    print({json.dumps(json.dumps(invalid_governing_text_response))})\n"
        "else:\n"
        f"    os.execv({real_gh!r}, [{real_gh!r}, *sys.argv[1:]])\n",
        encoding="utf-8",
    )
    base64_error_gh.chmod(0o755)
    live_page_edit_gh = root / "live-page-edit-gh.py"
    live_page_edit_gh.write_text(
        "#!/usr/bin/env python3\nimport json, os, subprocess, sys\n"
        f"real_gh = {real_gh!r}\n"
        f"expected_number = {pagination}\n"
        "is_family = any('WorkPackageIssueFamily' in argument for argument in sys.argv)\n"
        "after = any(argument.startswith(('after=', 'endCursor=')) and argument not in {'after=', 'endCursor='} for argument in sys.argv)\n"
        "if is_family and not after:\n"
        "    first = subprocess.run([real_gh, *sys.argv[1:]], text=True, capture_output=True, check=False)\n"
        "    if first.returncode != 0:\n"
        "        sys.stdout.write(first.stdout)\n"
        "        sys.stderr.write(first.stderr)\n"
        "        sys.exit(first.returncode)\n"
        "    label = subprocess.run([real_gh, 'api', '-X', 'POST', "
        f"'repos/{slug}/labels', '-f', 'name=live-comment-page', '-f', 'color=0366d6'], text=True, capture_output=True, check=False)\n"
        "    if label.returncode != 0:\n"
        "        sys.stderr.write(label.stdout + label.stderr)\n"
        "        sys.exit(label.returncode)\n"
        "    edit = subprocess.run([real_gh, 'issue', 'edit', str(expected_number), '--repo', "
        f"{slug!r}, '--body', 'LIVE-BODY-EDIT-AFTER-FIRST-COMMENT-PAGE\\n', '--add-label', 'live-comment-page'], text=True, capture_output=True, check=False)\n"
        "    if edit.returncode != 0:\n"
        "        sys.stderr.write(edit.stdout + edit.stderr)\n"
        "        sys.exit(edit.returncode)\n"
        "    sys.stdout.write(first.stdout)\n"
        "    sys.stderr.write(first.stderr)\n"
        "    sys.exit(0)\n"
        "os.execv(real_gh, [real_gh, *sys.argv[1:]])\n",
        encoding="utf-8",
    )
    live_page_edit_gh.chmod(0o755)
    malformed_page_shape_gh = root / "malformed-page-shape-gh.py"
    malformed_page_shape_gh.write_text(
        "#!/usr/bin/env python3\nimport json, os, subprocess, sys\n"
        "if any(argument.startswith(('after=', 'endCursor=')) and argument not in {'after=', 'endCursor='} for argument in sys.argv):\n"
        f"    result = subprocess.run([{real_gh!r}, *sys.argv[1:]], text=True, capture_output=True, check=False)\n"
        "    if result.returncode != 0:\n"
        "        sys.exit(result.returncode)\n"
        "    document = json.loads(result.stdout)\n"
        "    document['data']['repository']['issue']['body'] = 17\n"
        f"    document['data']['repository']['issue']['parent'] = {{'number': 'bad-parent', 'repository': {{'nameWithOwner': {slug!r}}}}}\n"
        "    print(json.dumps(document))\n"
        "else:\n"
        f"    os.execv({real_gh!r}, [{real_gh!r}, *sys.argv[1:]])\n",
        encoding="utf-8",
    )
    malformed_page_shape_gh.chmod(0o755)
    trace_gh = root / "trace-gh.py"
    trace_gh.write_text(
        "#!/usr/bin/env python3\nimport json, os, subprocess, sys\n"
        "input_text = sys.stdin.read() if '--input' in sys.argv else None\n"
        f"result = subprocess.run([{real_gh!r}, *sys.argv[1:]], input=input_text, text=True, capture_output=True, env={{**os.environ, 'GH_DEBUG': 'api'}})\n"
        "http = [line for line in result.stderr.splitlines() if line.startswith(('* Request', '> GET ', '> POST ', '> PATCH ', '> PUT ', '> DELETE '))]\n"
        "with open(os.environ['ITREE_GH_TRACE_LOG'], 'a', encoding='utf-8') as log:\n"
        "    log.write(json.dumps({'argv': sys.argv[1:], 'http': http, 'exit': result.returncode}) + '\\n')\n"
        "sys.stdout.write(result.stdout)\n"
        "sys.stderr.write(result.stderr)\n"
        "sys.exit(result.returncode)\n",
        encoding="utf-8",
    )
    trace_gh.chmod(0o755)
    state = FixtureState(
        repo=slug,
        root=root,
        checkout=checkout,
        selected=selected,
        selected_body=selected_body,
        roadmap=roadmap,
        roadmap_body=roadmap_body,
        roadmap_comment_id=roadmap_comment_id,
        roadmap_comment_url=roadmap_comment_url,
        binding_comment_id=binding_id,
        binding_comment_url=binding_url,
        cited=cited,
        cited_comment_id=cited_comment_id,
        citation_edge=citation_edge,
        citation_runtime_gh=citation_runtime_gh,
        citation_shape_gh=citation_shape_gh,
        content_shape_gh=content_shape_gh,
        malformed_issue_gh=malformed_issue_gh,
        governing_shape_gh=governing_shape_gh,
        base64_error_gh=base64_error_gh,
        trace_gh=trace_gh,
        large_text_size=len(large_text.encode("utf-8")),
        pull_number=pull_number,
        pagination=pagination,
        pagination_comments=pagination_comments,
        pagination_ids=pagination_ids,
        malformed=malformed,
        malformed_text=malformed_text,
        fenced=fenced,
        fenced_body=fenced_body,
        legacy=legacy,
        legacy_body=legacy_body,
        cycle_a=cycle_a,
        cycle_b=cycle_b,
        cycle_gh=cycle_gh,
        fail_comments_gh=fail_comments_gh,
        assertion_gh=assertion_gh,
        pinned=pinned,
        head=head,
        source_urls=source_urls,
        external_text=external_text,
        setup_elapsed_seconds=time.perf_counter() - started,
        python=run(["python", "--version"]).stdout.strip(),
    )
    run(["gh", "repo", "view", slug, "--json", "nameWithOwner,defaultBranchRef"])
    run(["gh", "api", f"repos/{slug}/contents/AGENTS.md?ref={head}", "--jq", ".sha"])
    run(
        [
            "gh",
            "issue",
            "view",
            str(selected),
            "--repo",
            slug,
            "--json",
            "number,body,title",
        ]
    )
    return state


def main() -> None:
    parser = argparse.ArgumentParser()
    subcommands = parser.add_subparsers(dest="command", required=True)
    create_parser = subcommands.add_parser("create")
    create_parser.add_argument("--root", type=Path, required=True)
    create_parser.add_argument("--output", type=Path, required=True)
    resume_parser = subcommands.add_parser("resume")
    resume_parser.add_argument("--slug", required=True)
    resume_parser.add_argument("--root", type=Path, required=True)
    resume_parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    if arguments.command == "create":
        create(arguments.root, arguments.output)
    if arguments.command == "resume":
        resume(arguments.slug, arguments.root, arguments.output)


if __name__ == "__main__":
    main()
