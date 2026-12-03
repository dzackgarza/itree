"""Real CLI boundary proofs for #50 and absorbed #49; no mocked GitHub."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from itree.github import GithubApi
from itree.models import RepoRef
from itree.traversal import build_dag
from itree.validate import find_root_ledger_candidates, is_grouping_issue

REPO = RepoRef(owner="dzackgarza", repo="itree-e2e-scratch")


@pytest.fixture(scope="module")
def reachable_count() -> int:
    dag = build_dag(REPO, GithubApi.from_repo_ref(REPO))
    roots = find_root_ledger_candidates(dag)
    assert len(roots) == 1
    count = sum(node.issue.is_open and not is_grouping_issue(node.issue.title)
                for node in dag.materialize_root(roots[0]).preorder())
    assert count > 1
    return count


def invoke(home: Path, config: str, *args: str) -> subprocess.CompletedProcess[str]:
    path = home / ".config/itree/config.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(config)
    env = dict(os.environ)
    env.setdefault("GH_CONFIG_DIR", str(Path.home() / ".config/gh"))
    env["HOME"] = str(home)
    return subprocess.run([sys.executable, "-m", "itree", *args], env=env,
                          text=True, capture_output=True, timeout=45, check=False)


@pytest.mark.parametrize("command", ["doctor", "next", "new", "triage", "tree"])
@pytest.mark.parametrize("delta", [1, 0, -1])
def test_cli_threshold(tmp_path: Path, reachable_count: int, command: str, delta: int) -> None:
    threshold = reachable_count + delta
    args = [command, REPO.slug]
    if command == "new":
        args.append("proof: no creation")
    else:
        args.append("--json")
    result = invoke(tmp_path, f"pr_scoping_threshold = {threshold}\n", *args)
    expected = (1,) if command == "new" else (0, 1, 2) if command == "doctor" else (0,)
    assert result.returncode in expected, result.stderr
    if command != "new":
        json.loads(result.stdout)
    else:
        assert "Nothing was created" in result.stdout
        assert "pending PRs" not in result.stdout
    if delta > 0:
        assert "itree help pr-scoping" not in result.stderr
    else:
        assert f"{reachable_count} reachable open work units" in result.stderr
        assert f"pr_scoping_threshold={threshold}" in result.stderr
        assert "global" in result.stderr
        assert "itree help pr-scoping" in result.stderr


def test_repo_overrides_and_global_fallback(tmp_path: Path, reachable_count: int) -> None:
    config = f'''pr_scoping_threshold = {reachable_count + 1}
max_open_work_units = {reachable_count + 1}
[pr_scoping_threshold_by_repo]
"{REPO.slug}" = {reachable_count}
[max_open_work_units_by_repo]
"{REPO.slug}" = {reachable_count - 1}
'''
    result = invoke(tmp_path, config, "doctor", REPO.slug)
    assert result.returncode in (0, 1, 2)
    assert f"max_open_work_units={reachable_count - 1} (per-repo)" in result.stdout
    assert f"pr_scoping_threshold={reachable_count}" in result.stderr
    assert "per-repo" in result.stderr
    fallback = invoke(tmp_path, config.replace(REPO.slug, "other/repo"), "doctor", REPO.slug)
    assert fallback.returncode == result.returncode
    assert "Q001" not in fallback.stdout
    assert "itree help pr-scoping" not in fallback.stderr


def test_guidance_help() -> None:
    result = subprocess.run([sys.executable, "-m", "itree", "help", "pr-scoping"],
                            capture_output=True, text=True, timeout=20, check=True)
    assert "Review overhead is per-PR" in result.stdout
    assert "Direct to main" in result.stdout
    assert "root cause" in result.stdout


def test_installed_wheel_guidance(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    dist = tmp_path / "dist"
    subprocess.run(["uv", "build", "--wheel", "--out-dir", str(dist)], cwd=root, check=True, timeout=45)
    wheel, = dist.glob("*.whl")
    target = tmp_path / "installed"
    subprocess.run(["uv", "pip", "install", "--no-deps", "--target", str(target), str(wheel)], check=True, timeout=30)
    result = subprocess.run([sys.executable, "-m", "itree", "help", "pr-scoping"],
                            env={**os.environ, "PYTHONPATH": str(target)}, cwd=tmp_path,
                            text=True, capture_output=True, check=True, timeout=15)
    assert result.stdout == (target / "itree/PR_SCOPING.md").read_text()
    assert result.stdout == (root / "src/itree/PR_SCOPING.md").read_text()
