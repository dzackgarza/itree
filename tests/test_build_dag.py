"""Production-boundary proof for graph construction."""

from itree.github import GithubApi
from itree.models import RepoRef
from itree.traversal import build_dag

SCRATCH = RepoRef(owner="dzackgarza", repo="itree-e2e-scratch")


def test_build_dag_materializes_the_live_scratch_tree() -> None:
    """The production GraphQL and REST clients produce the published tree."""
    dag = build_dag(SCRATCH, api=GithubApi.from_repo_ref(SCRATCH))

    root = next(issue for issue in dag.issues.values() if issue.title == "Ledger: dzackgarza/itree-e2e-scratch")
    tree = dag.materialize_root(root.number)
    titles = [node.issue.title for node in tree.preorder()]

    assert titles == [
        "Ledger: dzackgarza/itree-e2e-scratch",
        "Milestone: v1",
        "Editor preview sync",
    ]
