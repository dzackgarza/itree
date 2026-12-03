"""`itree next` skips a work unit that waits for review in an open, mergeable closing PR.

Live fixture: under ledger #1 of dzackgarza/itree-e2e-scratch-foreign, work unit #13
comes first, then the foreign ready unit dzackgarza/itree-e2e-scratch#13, then the ready
sibling #16. PR #14 was opened by the ai-review-ci OpenCode worker with `GITHUB_TOKEN`,
so GitHub records no closing link, and its body says `Closes #13`.
"""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

FIXTURE = "dzackgarza/itree-e2e-scratch-foreign"
FOREIGN = "dzackgarza/itree-e2e-scratch"


def _itree(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "itree.cli", *args], capture_output=True, text=True, check=False, timeout=120)


def _gh(*args: str) -> str:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True, timeout=60).stdout


def _next_issue() -> str:
    result = _itree("next", "--json", FIXTURE)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)["html_url"]


def _assert_pr_14_pending() -> None:
    pr = json.loads(_gh("pr", "view", "14", "--repo", FIXTURE, "--json", "state,isDraft,mergeable,body,baseRefName"))
    assert (pr["state"], pr["isDraft"], pr["mergeable"], pr["baseRefName"]) == ("OPEN", False, "MERGEABLE", "main")
    assert "Closes #13" in pr["body"]


def test_next_names_the_foreign_unit_that_shares_the_number_of_the_local_unit_under_review() -> None:
    _assert_pr_14_pending()

    assert _next_issue() == f"https://github.com/{FOREIGN}/issues/13"


@pytest.mark.serial
def test_next_names_the_local_unit_again_when_its_pr_becomes_a_draft() -> None:
    _assert_pr_14_pending()

    _gh("pr", "ready", "14", "--undo", "--repo", FIXTURE)
    try:
        assert _next_issue() == f"https://github.com/{FIXTURE}/issues/13"
    finally:
        _gh("pr", "ready", "14", "--repo", FIXTURE)
