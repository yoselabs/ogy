"""Repository discovery and lock safety (ogy-saye, ogy-7a6p)."""

lazy from pathlib import Path

import pytest

from ogy import cli, init, ops, rounds, scratch, target, writes

PROBES = [init.git_dir, ops.git_dir, rounds.git_dir, scratch.git_dir, target.git_dir, writes.git_dir]


def metadata(path: Path) -> Path:
    path.mkdir(parents=True)
    (path / "HEAD").write_text("ref: refs/heads/main\n")
    (path / "objects").mkdir()
    (path / "refs").mkdir()
    return path


@pytest.mark.parametrize("probe", PROBES)
def test_checkout_and_subdirectory_keep_the_enclosing_git_directory(tmp_path, probe):
    git = metadata(tmp_path / ".git")
    child = tmp_path / "nested" / "fixture"
    child.mkdir(parents=True)
    (child / "ogy.yml").write_text("land: main\n")
    assert probe(tmp_path) == git
    assert probe(child) == git
    code, lines = cli.run(["--repo", str(child), "migrate"])
    assert code == cli.OK, lines


@pytest.mark.parametrize("probe", PROBES)
def test_stray_ancestor_lock_is_not_a_repository(tmp_path, probe):
    git = tmp_path / ".git"
    git.mkdir()
    lock = git / "ogy.lock"
    lock.write_text("stray lock\n")
    child = tmp_path / "nested"
    child.mkdir()
    assert probe(child) is None
    assert probe(tmp_path) is None
    code, lines = cli.run(["--repo", str(child), "migrate"])
    assert code == cli.REFUSED and "not a Git repository" in "\n".join(lines)
    assert lock.read_text() == "stray lock\n"


@pytest.mark.parametrize("command", ["migrate", "check", "remove"])
def test_dangling_gitdir_never_creates_a_directory(tmp_path, command):
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    (checkout / ".git").write_text("gitdir: ../absent/.git\n")
    args = ["product/app/quantity/fee", "--why", "test"] if command == "remove" else []
    cli.run(["--repo", str(checkout), command, *args])
    assert not (tmp_path / "absent").exists()
    assert writes.git_dir(checkout) is None


@pytest.mark.parametrize("command", ["migrate", "remove"])
def test_dangling_gitdir_is_refused_even_without_validation(tmp_path, monkeypatch, command):
    """ogy-yxi0: Given bypassed discovery, locking refuses without creating the dangling Git directory."""
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    (checkout / ".git").write_text("gitdir: ../absent/.git\n")
    git = tmp_path / "absent" / ".git"
    monkeypatch.setattr(writes, "git_dir", lambda _: git)
    monkeypatch.setattr(ops, "git_dir", lambda _: git)
    args = ["product/app/quantity/fee", "--why", "test"] if command == "remove" else []

    code, lines = cli.run(["--repo", str(checkout), command, *args])

    assert not git.parent.exists()
    assert code == cli.REFUSED and f"{checkout} is not a Git repository" in "\n".join(lines)


def test_reading_dangling_gitdir_is_refused_even_without_validation(tmp_path, monkeypatch):
    """ogy-yxi0: Given bypassed discovery, a read lock also refuses without creating directories."""
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    (checkout / ".git").write_text("gitdir: ../absent/.git\n")
    git = tmp_path / "absent" / ".git"
    monkeypatch.setattr(writes, "git_dir", lambda _: git)

    with pytest.raises(writes.RefusalError, match="is not a Git repository"), writes.reading(target.Target(checkout)):
        pytest.fail("a read must refuse before entering the missing Git directory")

    assert not git.parent.exists()


@pytest.mark.parametrize("probe", PROBES)
def test_linked_worktree_keeps_its_own_git_directory(tmp_path, probe):
    common = metadata(tmp_path / "main" / ".git")
    git = common / "worktrees" / "linked"
    git.mkdir(parents=True)
    (git / "HEAD").write_text("ref: refs/heads/linked\n")
    (git / "commondir").write_text("../..\n")
    checkout = tmp_path / "linked"
    checkout.mkdir()
    (checkout / ".git").write_text("gitdir: ../main/.git/worktrees/linked\n")
    (git / "gitdir").write_text(str(checkout / ".git") + "\n")
    child = checkout / "nested"
    child.mkdir()
    assert probe(checkout) == git
    assert probe(child) == git
