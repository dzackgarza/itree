"""`itree next` skips a work unit that waits for review in an open, mergeable closing PR.

Live fixture: dzackgarza/itree-e2e-scratch-foreign #13 is the repository's only open
work unit. Its PR #14 was opened by the ai-review-ci OpenCode worker with
`GITHUB_TOKEN`, so GitHub records no closing link, and its body says `Closes #13`.
"""

from __future__ import annotations

import json
import subprocess
import sys

from itree.github import closing_issue_numbers

FIXTURE = "dzackgarza/itree-e2e-scratch-foreign"


def _itree(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "itree.cli", *args], capture_output=True, text=True, check=False, timeout=120)


def test_next_skips_the_only_unit_while_its_bot_opened_pr_is_open_and_mergeable() -> None:
    pr = json.loads(
        subprocess.run(
            ["gh", "pr", "view", "14", "--repo", FIXTURE, "--json", "state,isDraft,mergeable,body,baseRefName"],
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        ).stdout
    )
    assert (pr["state"], pr["isDraft"], pr["mergeable"], pr["baseRefName"]) == ("OPEN", False, "MERGEABLE", "main")
    assert "Closes #13" in pr["body"]

    result = _itree("next", "--json", FIXTURE)

    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {}


def test_closing_keywords_name_the_issues_that_github_would_close() -> None:
    body = """Closes #10
fixes: #11 and Resolved dzackgarza/itree-e2e-scratch-foreign#12
FIX https://github.com/dzackgarza/itree-e2e-scratch-foreign/issues/13
Closes other-owner/other-repo#14
Refs #15, disclosed #16, see #17
"""

    assert closing_issue_numbers(body, FIXTURE) == frozenset({10, 11, 12, 13})
