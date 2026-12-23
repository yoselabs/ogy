"""Test repositories ignore host config and ancestor repositories (ogy-ji3o)."""

import ast
import os
from pathlib import Path

import pytest
from git_porcelain import GitError, run_git
from tests.conftest import init_repo, isolate_git


@pytest.mark.parametrize("branch", ["main", "feature"])
def test_repositories_ignore_host_config_and_keep_local_hooks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, branch: str):
    hooks = tmp_path / "host-hooks"
    hooks.mkdir()
    failing = hooks / "pre-commit"
    failing.write_text("#!/bin/sh\nexit 1\n")
    failing.chmod(0o755)
    hostile = tmp_path / "host.gitconfig"
    hostile.write_text(
        f"[commit]\n gpgsign = true\n[init]\n defaultBranch = trunk\n[core]\n hooksPath = {hooks}\n"
        "[user]\n name = Host\n email = host@example.invalid\n"
    )
    # Replace both config sources before applying the same isolation every test receives.
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(hostile))
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", str(hostile))
    monkeypatch.setenv("GIT_CONFIG_COUNT", "0")
    assert run_git(tmp_path, "config", "commit.gpgsign", ambient=os.environ).strip() == "true"
    assert run_git(tmp_path, "config", "init.defaultBranch", ambient=os.environ).strip() == "trunk"
    assert run_git(tmp_path, "config", "core.hooksPath", ambient=os.environ).strip() == str(hooks)
    isolate_git(monkeypatch, tmp_path)
    root = tmp_path / "repo"
    root.mkdir()
    init_repo(root, branch)
    assert run_git(root, "symbolic-ref", "--short", "HEAD", ambient=os.environ).strip() == branch
    assert not run_git(root, "status", "--porcelain", ambient=os.environ)
    assert run_git(root, "config", "user.name", ambient=os.environ).strip() == "ogy-test"
    assert run_git(root, "config", "user.email", ambient=os.environ).strip() == "test@ogy.invalid"
    assert os.environ["GIT_CONFIG_NOSYSTEM"] == "1"
    # No identity or signing flags here: the common environment must suffice.
    run_git(root, "commit", "--allow-empty", "-qm", "empty", ambient=os.environ)
    local = root / ".git/hooks/pre-commit"
    local.parent.mkdir()
    local.write_text("#!/bin/sh\nprintf ran > hook-ran\nexit 1\n")
    local.chmod(0o755)
    with pytest.raises(GitError):
        run_git(root, "commit", "--allow-empty", "-qm", "blocked", ambient=os.environ)
    assert (root / "hook-ran").read_text() == "ran"


def test_discovery_stops_before_an_ancestor_repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    init_repo(tmp_path)
    ceiling = tmp_path / "sandbox"
    child = ceiling / "outside"
    child.mkdir(parents=True)
    # A real ancestor repository reproduces the stray /tmp/.git failure without touching /tmp.
    isolate_git(monkeypatch, ceiling)
    with pytest.raises(GitError):
        run_git(child, "rev-parse", "--show-toplevel", ambient=os.environ)
    init_repo(child)
    assert Path(run_git(child, "rev-parse", "--show-toplevel", ambient=os.environ).strip()) == child


def initialization_sites(path: Path) -> list[int]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    runners = {"run_git"}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "git_porcelain":
            runners.update(alias.asname or alias.name for alias in node.names if alias.name == "run_git")
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
        if name == "init" or (
            name in runners and len(node.args) > 1 and isinstance(node.args[1], ast.Constant) and node.args[1].value == "init"
        ):
            found.append(node.lineno)
    return found


def test_only_the_shared_helper_initializes_repositories():
    tests = Path(__file__).parents[1]
    helper = tests / "conftest.py"
    tree = ast.parse(helper.read_text())
    allowed = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "init_repo")
    assert allowed.end_lineno is not None
    violations = [
        f"{path.name}:{line}"
        for path in sorted(tests.rglob("*.py"))
        for line in initialization_sites(path)
        if path != helper or not allowed.lineno <= line <= allowed.end_lineno
    ]
    assert not violations, f"Use tests.conftest.init_repo: {violations}"


@pytest.mark.parametrize(
    "source, count",
    [
        ('run_git(root, "init", ambient=env)', 1),
        ('from git_porcelain import run_git as git\ngit(root, "init", ambient=env)', 1),
        ('git_porcelain.run_git(root, "init", ambient=env)', 1),
        ("repo.init()", 1),
        ('run_git(root, "commit", "-m", "init", ambient=env)', 0),
        ("init_repo(root)", 0),
    ],
)
def test_initialization_guard_recognizes_bypasses(tmp_path: Path, source: str, count: int):
    path = tmp_path / "example.py"
    path.write_text(source)
    assert len(initialization_sites(path)) == count
