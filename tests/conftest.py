"""Shared sandbox and fixtures that can run without v1."""

from __future__ import annotations

import os
import shutil
import tempfile
from copy import deepcopy
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING

import any_yaml
import pytest
from git_porcelain import run_git
from git_porcelain.testing import apply_hermetic_env

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator


pytest_plugins = ["tests.v3_protection", "tests.session_timing", "tests.session_basetemp", "tests.xdist_groups"]


@pytest.fixture(autouse=True)
def pains_need_no_guard_here(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """The fixtures' pains are not about guards (C7b): the check is silent everywhere but in `tests/check/test_v3_guards.py`."""
    if request.module.__name__.rsplit(".", 1)[-1] != "test_v3_guards":
        monkeypatch.setattr("ogy.check.checks.check_guards", lambda _snapshot: [])


@pytest.fixture(autouse=True)
def fixtures_cite_no_real_source(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """The fixtures' `src` places are invented (C1c): the inspection is silent everywhere but in `tests/check/test_v3_src_resolves.py`."""
    if request.module.__name__.rsplit(".", 1)[-1] != "test_v3_src_resolves":
        monkeypatch.setattr("ogy.check.checks.check_sources", lambda _snapshot: [])


@pytest.fixture(autouse=True)
def fixtures_ignore_put_refusals(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """The fixtures create reasonless decisions, null unnamed addresses and set an independent `chose` on purpose: the three put refusals
    are silent everywhere but in `tests/write/test_v3_put_refusals.py`."""
    if request.module.__name__.rsplit(".", 1)[-1] != "test_v3_put_refusals":
        for name in ("reasonless_creations", "stale_picks", "unnamed_removals"):
            monkeypatch.setattr(f"ogy.write.put_refusals.{name}", lambda *_args: [])


@pytest.fixture(autouse=True)
def fixtures_are_not_lean(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """The fixtures' questions and labels are long, backticked or two-text on purpose: the lean-language refusal, check and filler hint
    are silent everywhere but in `tests/check/test_v3_lean_language.py`."""
    if request.module.__name__.rsplit(".", 1)[-1] != "test_v3_lean_language":
        monkeypatch.setattr("ogy.write.put_refusals.refuse_lean_language", lambda *_args: [])
        monkeypatch.setattr("ogy.check.checks.check_lean_language", lambda _snapshot: [])
        monkeypatch.setattr("ogy.write.transactions.filler_hints", lambda *_args: [])


@pytest.fixture
def v3_root(tmp_path: Path) -> Path:
    root = tmp_path / "entries"
    root.mkdir()
    return root


@pytest.fixture(scope="session")
def v3_fixtures(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A copy of `tests/fixtures/v3` for this worker. The CLI locks the folder it reads (exclusive for a writer and for a
    first read of an unmarked folder, shared for later reads), so two workers sharing one fixture can get "base busy"
    (ogy-6vmo). Tests that run the CLI on a fixture read this copy."""
    copy = tmp_path_factory.mktemp("v3-fixtures") / "v3"
    shutil.copytree(Path(__file__).parent / "fixtures" / "v3", copy)
    return copy


@pytest.fixture(scope="session")
def t1_capture(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A copy of `evals/T1-capture` for this worker, for the same reason as `v3_fixtures` (ogy-6vmo)."""
    copy = tmp_path_factory.mktemp("t1-capture") / "T1-capture"
    shutil.copytree(Path(__file__).parents[1] / "evals/T1-capture", copy)
    return copy


@pytest.fixture(scope="session", autouse=True)
def private_temporary_folder(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    """The session's own temporary folder (`TMPDIR`, `tempfile`): a test that makes a `tmp*` folder and leaves it fails the session at
    its end, instead of filling the shared RAM disk (ogy-x2sn). Under xdist each worker has its own."""
    folder = tmp_path_factory.mktemp("temporary")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("TMPDIR", str(folder))
        patch.setattr(tempfile, "tempdir", str(folder))
        yield folder
    left = sorted(path.name for path in folder.iterdir())
    assert not left, f"tests left {len(left)} entries in the temporary folder (use tmp_path, or clean up): {left[:10]}"


@pytest.fixture(scope="session", autouse=True)
def private_lock_folder(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    """One inherited lock namespace per worker; released lock inodes live until session cleanup."""
    container = tmp_path_factory.mktemp("lock-home")
    folder = container / "locks"
    folder.mkdir(mode=0o700)
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("OGY_V3_LOCK_HOME", str(folder))
        try:
            yield folder
        finally:
            shutil.rmtree(folder)
            left = sorted(path.name for path in container.iterdir())
            assert not left, f"tests left {len(left)} entries beside the lock folder: {left[:10]}"


@pytest.fixture(scope="session", autouse=True)
def private_cache_folder(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    """One cache of decoded documents per worker, never the account's; what the shell selects (`OGY_CACHE`) is dropped."""
    folder = tmp_path_factory.mktemp("cache-home") / "ogy"
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("OGY_CACHE_HOME", str(folder))
        patch.delenv("OGY_CACHE", raising=False)
        yield folder


@pytest.fixture(scope="session")
def yaml_loader() -> Callable[[str], object]:
    return cache(any_yaml.load)


@pytest.fixture
def cached_yaml(monkeypatch: pytest.MonkeyPatch, yaml_loader: Callable[[str], object]) -> None:
    """Reuse parsing by full content in read-heavy scenarios; every caller still gets fresh mutable data."""
    monkeypatch.setattr(any_yaml, "load", lambda text: deepcopy(yaml_loader(text)))


IDENTITY = ("-c", "user.name=ogy-test", "-c", "user.email=test@ogy.invalid", "-c", "commit.gpgsign=false")


def isolate_git(monkeypatch: pytest.MonkeyPatch, ceiling: Path) -> None:
    """Keep every Git call, including discovery outside a repository, inside the test's sandbox."""
    apply_hermetic_env(
        monkeypatch,
        config={
            "user.name": "ogy-test",
            "user.email": "test@ogy.invalid",
            "commit.gpgsign": "false",
            "init.defaultBranch": "main",
            "init.templateDir": "",
        },
    )
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", os.devnull)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(ceiling))
    # `answer` and `put` ask the remote where main is: a test reaches only repositories on disk, never the network.
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")


@pytest.fixture(autouse=True)
def git_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    isolate_git(monkeypatch, tmp_path.parent)


def init_repo(root: Path, branch: str = "main") -> Path:
    """Create an empty repository under the isolated Git environment, with hooks available locally."""
    run_git(root, "init", "-q", "-b", branch, ambient=os.environ)
    # A project opens ready (decision/project-opens-ready): `ogy check` reports a repository with no entry that starts ogy.
    (root / ".mcp.json").write_text(
        '{"mcpServers": {"ogy": {"command": "uv", "args": ["run", "--frozen", "--no-sync", "python", "-I", "-m", "ogy", "mcp"]}}}\n'
    )
    # Ignored, so a fresh repository still reads clean and a commit never carries it.
    exclude = root / ".git/info/exclude"
    exclude.parent.mkdir(exist_ok=True)
    exclude.write_text(exclude.read_text() + ".mcp.json\n" if exclude.exists() else ".mcp.json\n")
    return root


def commit(repo: Path, message: str) -> str:
    run_git(repo, *IDENTITY, "add", "-A", ambient=os.environ)
    run_git(repo, *IDENTITY, "commit", "-q", "-m", message, ambient=os.environ)
    return run_git(repo, "rev-parse", "HEAD", ambient=os.environ).strip()


@pytest.fixture
def git_repo(tmp_path: Path) -> Path:
    """A Git repository with one commit and nothing of any ontology: the v3 tests lay out their own entries."""
    init_repo(tmp_path)
    (tmp_path / "README.md").write_text("a repository\n")
    commit(tmp_path, "first")
    return tmp_path


@pytest.fixture
def selected_repo(git_repo: Path) -> tuple[Path, str]:
    """`git_repo` with a v3 constitution entry committed, and that commit."""
    entry = git_repo / "entries/area/constitution.yml"
    entry.parent.mkdir(parents=True)
    entry.write_text("kind: area\nid: constitution\narea: constitution\n")
    return git_repo, commit(git_repo, "v3 repository selection")
