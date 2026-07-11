"""Live account/repository scan boundary proof."""

from itree.github import list_repos
from itree.models import RepoRef
from itree.traversal import build_dag
from itree.validate import repo_health

SCRATCH = RepoRef(owner="dzackgarza", repo="itree-e2e-scratch")


def test_live_owner_listing_includes_the_disposable_integration_repository() -> None:
    refs = list_repos(SCRATCH.owner)
    assert SCRATCH in refs


def test_live_repository_health_reports_the_next_work_unit() -> None:
    health = repo_health(build_dag(SCRATCH))
    assert health.slug == SCRATCH.slug
    assert health.next_work_unit.kind == "present"
    assert health.next_work_unit.ref.number == 5
