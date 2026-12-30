from __future__ import annotations

import os
import stat
from typing import TYPE_CHECKING

import pytest
from git_porcelain import config_get, run_git
from tests.conftest import commit_files
from tests.repository_images import PreparedRepositories, RepositoryImage

if TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.parametrize(("key", "expected"), [("maintenance.auto", "false"), ("gc.auto", "0")])
def test_repository_images_have_no_automatic_housekeeping(git_repo: Path, key: str, expected: str) -> None:
    assert config_get(git_repo, key, ambient=os.environ) == expected


def test_restored_repositories_have_independent_files_refs_modes_and_links(git_repo: Path) -> None:
    script = git_repo / "tool"
    script.write_text("executable\n")
    script.chmod(0o751)
    (git_repo / "alias").symlink_to("tool")
    commit_files(git_repo, "tool")
    original_head = run_git(git_repo, "rev-parse", "HEAD", ambient=os.environ)
    image = RepositoryImage.read(git_repo)
    copies = git_repo / "copies"
    copies.mkdir()
    first, second = copies / "first", copies / "second"
    image.restore(first)
    image.restore(second)

    (first / "tool").write_text("changed\n")
    (first / "alias").unlink()
    (first / "untracked").write_text("private\n")
    commit_files(first, "changed")

    for root in (git_repo, second):
        assert run_git(root, "rev-parse", "HEAD", ambient=os.environ) == original_head
        assert (root / "tool").read_text() == "executable\n"
        assert stat.S_IMODE((root / "tool").stat().st_mode) == 0o751
        assert (root / "alias").readlink().as_posix() == "tool"
        assert not (root / "untracked").exists()
    image.restore(first)
    assert RepositoryImage.read(first) == image
    assert run_git(first, "status", "--porcelain", ambient=os.environ) == ""


def test_prepared_setups_distinguish_input_bytes_modes_links_and_steps(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    source = root / "source"
    source.write_text("initial\n")
    source.chmod(0o600)
    initial = RepositoryImage.read(root)
    prepared = PreparedRepositories()
    calls: list[str] = []

    def build() -> None:
        calls.append(source.read_text())
        (root / "result").write_text(source.read_text())

    prepared.apply(root, ("setup",), build)
    (root / "result").write_text("poison\n")
    initial.restore(root)
    prepared.apply(root, ("setup",), build)
    assert calls == ["initial\n"]
    assert (root / "result").read_text() == "initial\n"

    initial.restore(root)
    prepared.apply(root, ("another setup",), build)
    initial.restore(root)
    source.write_text("changed\n")
    prepared.apply(root, ("setup",), build)
    initial.restore(root)
    source.chmod(0o700)
    prepared.apply(root, ("setup",), build)
    initial.restore(root)
    (root / "alias").symlink_to("source")
    prepared.apply(root, ("setup",), build)
    assert calls == ["initial\n", "initial\n", "changed\n", "initial\n", "initial\n"]


def test_failed_and_evicted_setups_are_built_again(tmp_path: Path) -> None:
    prepared = PreparedRepositories(capacity=1)
    initial = RepositoryImage.read(tmp_path)
    calls: list[str] = []

    def failed() -> None:
        calls.append("failed")
        (tmp_path / "partial").write_text("incomplete\n")
        message = "setup failed"
        raise RuntimeError(message)

    for _ in range(2):
        initial.restore(tmp_path)
        with pytest.raises(RuntimeError, match="setup failed"):
            prepared.apply(tmp_path, ("broken",), failed)
    assert calls == ["failed", "failed"]

    def complete() -> None:
        calls.append("complete")

    for steps in (("one",), ("two",), ("one",)):
        initial.restore(tmp_path)
        prepared.apply(tmp_path, steps, complete)
    assert calls == ["failed", "failed", "complete", "complete", "complete"]
