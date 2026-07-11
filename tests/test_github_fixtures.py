"""Captured-response parsing plus live GitHub API boundary proof."""

import json
from pathlib import Path
from typing import Any

from itree.github import GithubApi
from itree.models import GithubIssue, IssueState, RepoRef

FIXTURE_DIR = Path(__file__).parent / "fixtures"
SCRATCH = RepoRef(owner="dzackgarza", repo="itree-e2e-scratch")


def load_fixture(name: str) -> dict[str, Any]:
    with open(FIXTURE_DIR / name) as fixture:
        return json.load(fixture)


def test_captured_issue_response_parses_to_the_public_model() -> None:
    issue = GithubIssue.model_validate(load_fixture("issue_single.json"))
    assert issue.number == 42
    assert issue.state == IssueState.open
    assert issue.html_url == "https://github.com/testowner/testrepo/issues/42"


def test_live_api_reads_the_published_graph_and_parent_relationships() -> None:
    api = GithubApi.from_repo_ref(SCRATCH)
    nodes = api.fetch_repo_graph()
    by_number = {int(node["number"]): node for node in nodes}
    root = next(number for number, node in by_number.items() if node["title"] == "Ledger: dzackgarza/itree-e2e-scratch")
    milestone = next(number for number, node in by_number.items() if node["title"] == "Milestone: v1")
    work_unit = next(number for number, node in by_number.items() if node["title"] == "Editor preview sync")

    assert api.get_parent_number(milestone) == root
    assert api.get_parent_number(work_unit) == milestone
    assert [child.number for child in api.list_subissues(milestone)] == [work_unit]
