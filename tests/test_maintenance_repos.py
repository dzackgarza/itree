"""Repository purpose selection at the real GitHub catalog boundary."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path

import pytest

from itree.github import list_repos


def _gh(*args: str) -> str:
    return subprocess.run(
        ["gh", *args], text=True, capture_output=True, check=True, timeout=30,
    ).stdout


def _delete_and_verify(slug: str) -> None:
    _gh("repo", "delete", slug, "--yes")
    result = subprocess.run(
        ["gh", "api", "-i", f"repos/{slug}"],
        text=True, capture_output=True, timeout=30,
    )
    assert result.returncode != 0, f"Temporary repository still exists: {slug}"
    assert result.stdout.splitlines()[0].split()[1] == "404", result.stdout + result.stderr
    print(f"Verified deleted repository {slug}: HTTP 404")


def _cli(*args: str, timeout: int = 60) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "itree", *args],
        text=True, capture_output=True, timeout=timeout,
    )


def test_filter_uses_exact_marker_and_qualified_anchors() -> None:
    from itree.github import GENERATED_FIXTURE_DESCRIPTION, maintenance_candidates

    marker = GENERATED_FIXTURE_DESCRIPTION
    records = [
        {"name": "generated", "description": marker},
        {"name": "itree-harness-1234567890", "description": None},
        {"name": "itree-work-package-123-4567890", "description": "real project"},
        {"name": "near-marker", "description": marker + " extra"},
        {"name": "ITREE-E2E-SCRATCH", "description": "anchor"},
        {"name": "itree-e2e-scratch-foreign", "description": None},
        {"name": "no-description"},
    ]
    assert [record["name"] for record in maintenance_candidates("DZackGarza", records)] == [
        "itree-harness-1234567890", "itree-work-package-123-4567890", "near-marker", "no-description",
    ]
    assert [record["name"] for record in maintenance_candidates("other-owner", records)] == [
        "itree-harness-1234567890", "itree-work-package-123-4567890", "near-marker",
        "ITREE-E2E-SCRATCH", "itree-e2e-scratch-foreign", "no-description",
    ]
    assert maintenance_candidates("dzackgarza", []) == []


def test_fixture_marker_verification_rejects_wrong_identity_or_description() -> None:
    from itree.github import GENERATED_FIXTURE_DESCRIPTION, verify_fixture_marker

    slug = "dzackgarza/example"
    marker = GENERATED_FIXTURE_DESCRIPTION
    verify_fixture_marker(slug, json.dumps({"nameWithOwner": "DZackGarza/Example", "description": marker}))
    for payload in (
        {"nameWithOwner": slug, "description": "not a fixture"},
        {"nameWithOwner": "other/example", "description": marker},
        {"nameWithOwner": slug},
    ):
        with pytest.raises(RuntimeError):
            verify_fixture_marker(slug, json.dumps(payload))


def _native_catalog(owner: str) -> list[dict]:
    return json.loads(_gh("repo", "list", owner, "--no-archived", "--limit", "1000", "--json", "nameWithOwner,description,isFork,issues"))


def _expected_candidates(records: list[dict]) -> list[str]:
    return [
        item["nameWithOwner"] for item in records
        if item["description"] != "itree-generated-fixture: disposable acceptance repository"
        and item["nameWithOwner"].casefold() not in {
            "dzackgarza/itree-e2e-scratch", "dzackgarza/itree-e2e-scratch-foreign",
        }
    ]


def _scan_slugs(result: subprocess.CompletedProcess[str]) -> set[str]:
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    return {row["slug"] for row in report["repos"]} | {row["repo"] for row in report["errors"]}


@pytest.mark.serial
def test_live_marker_creation_and_catalog_selection() -> None:
    from itree.github import GENERATED_FIXTURE_DESCRIPTION, fixture_repo_create_args, verify_fixture_marker

    owner = _gh("api", "user", "--jq", ".login").strip()
    nonce = time.time_ns()
    marked = f"{owner}/itree-harness-{nonce}"
    lookalike = f"{owner}/itree-work-package-0-{nonce}"
    with ExitStack() as cleanup:
        for slug, args in (
            (marked, fixture_repo_create_args(marked)),
            (lookalike, ["gh", "repo", "create", lookalike, "--private"]),
        ):
            _gh(*args[1:], "--add-readme")
            cleanup.callback(_delete_and_verify, slug)
            _gh("issue", "create", "-R", slug, "--title", "Fixture selection proof", "--body", "Temporary test issue")
        verify_fixture_marker(marked, _gh("repo", "view", marked, "--json", "nameWithOwner,description"))
        deadline = time.monotonic() + 45
        while True:
            raw = _native_catalog(owner)
            records = {item["nameWithOwner"]: item for item in raw}
            if all(slug in records and records[slug]["issues"]["totalCount"] > 0 for slug in (marked, lookalike)):
                break
            assert time.monotonic() < deadline, "created fixtures did not appear in native catalog"
            time.sleep(2)
        assert records[marked]["description"] == GENERATED_FIXTURE_DESCRIPTION
        assert records[lookalike]["description"] != GENERATED_FIXTURE_DESCRIPTION
        ordinary = {repo.slug for repo in list_repos(owner)}
        assert {marked, lookalike} <= ordinary
        filtered = {repo.slug for repo in list_repos(owner, maintenance=True)}
        assert marked not in filtered and lookalike in filtered
        before = _native_catalog(owner)
        result = _cli("maintenance-repos", owner, "--json")
        assert result.returncode == 0, result.stderr
        candidates = json.loads(result.stdout)
        after = _native_catalog(owner)
        assert candidates in [_expected_candidates(before), _expected_candidates(after)]
        assert marked not in candidates and lookalike in candidates
        pages = json.loads(_gh("api", "--paginate", "--slurp", "user/repos?affiliation=owner&per_page=100"))
        rest_inventory = [
            {"nameWithOwner": item["full_name"], "description": item["description"]}
            for page in pages for item in page if not item["archived"]
        ]
        assert set(candidates) == set(_expected_candidates(rest_inventory))
        assert any(item["isFork"] and item["nameWithOwner"] in candidates for item in after)
        assert any((item["issues"] is None or item["issues"]["totalCount"] == 0) and item["nameWithOwner"] in candidates for item in after)
        lines = _cli("maintenance-repos", owner)
        assert lines.returncode == 0, lines.stderr
        assert set(lines.stdout.splitlines()) == set(candidates)
        expected_ordinary = {
            item["nameWithOwner"] for item in after
            if not item["isFork"] and item["issues"] is not None and item["issues"]["totalCount"] > 0
        }
        expected_maintenance = expected_ordinary & set(candidates)
        with ThreadPoolExecutor(max_workers=2) as pool:
            normal_scan = pool.submit(_cli, "scan", owner, "--json", timeout=240)
            maintenance_scan = pool.submit(_cli, "scan", owner, "--maintenance", "--json", timeout=240)
            normal_slugs = _scan_slugs(normal_scan.result())
            maintenance_slugs = _scan_slugs(maintenance_scan.result())
        assert normal_slugs == expected_ordinary
        assert maintenance_slugs == expected_maintenance
        assert marked in normal_slugs and marked not in maintenance_slugs
        assert lookalike in normal_slugs and lookalike in maintenance_slugs
        assert {"dzackgarza/itree-e2e-scratch", "dzackgarza/itree-e2e-scratch-foreign"} <= normal_slugs
        assert not {"dzackgarza/itree-e2e-scratch", "dzackgarza/itree-e2e-scratch-foreign"} & maintenance_slugs


def test_listing_failure_is_not_an_empty_success(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "itree", "maintenance-repos", "dzackgarza", "--json"],
        env={**os.environ, "PATH": str(tmp_path)},
        text=True, capture_output=True, timeout=30,
    )
    assert result.returncode == 3
    assert not result.stdout.strip()
    assert result.stderr.strip()
