from __future__ import annotations

import os
from pathlib import Path
from shutil import copytree
from typing import TYPE_CHECKING, Unpack

import pytest
from git_porcelain import GitUnavailable, run_git
from git_porcelain.real import Done, RealRepo
from tests.conftest import commit

from ogy.storage import git_reader

if TYPE_CHECKING:
    from tests.git_spawns import TryRun


def spawned(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, ...]]:
    calls: list[tuple[str, ...]] = []
    original = RealRepo.try_run

    def count(self: RealRepo, cwd: Path, *args: str, **kwargs: Unpack[TryRun]) -> Done:
        calls.append(args)
        return original(self, cwd, *args, **kwargs)

    monkeypatch.setattr(RealRepo, "try_run", count)
    return calls


def test_head_history_uses_the_repository_it_just_discovered(git_repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    committed_shop = git_repo / "entries"
    copytree(Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries", committed_shop)
    commit(git_repo, "entries-layout shop")
    calls = spawned(monkeypatch)
    expected = {path: path.read_bytes() for path in committed_shop.glob("history/events/*.yml")}
    assert git_reader.head_event_files(committed_shop, None) == expected
    assert calls.count(("rev-parse", "--show-toplevel")) == 1


def test_head_history_keeps_the_containment_check(git_repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    other = git_repo / "other"
    run_git(git_repo, "clone", "-q", ".", str(other), ambient=os.environ)
    original = RealRepo.try_run

    def discover(self: RealRepo, cwd: Path, *args: str, **kwargs: Unpack[TryRun]) -> Done:
        if args == ("rev-parse", "--show-toplevel"):
            return Done(0, str(other).encode() + b"\n", "")
        return original(self, cwd, *args, **kwargs)

    monkeypatch.setattr(RealRepo, "try_run", discover)
    with pytest.raises(git_reader.SnapshotUsageError, match="snapshot target outside repository"):
        git_reader.head_event_files(git_repo, None)


def test_immutable_object_reads_are_reused_only_inside_the_operation(git_repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = git_repo / "saved.yml"
    path.write_bytes(b"first")
    commit(git_repo, "first object")
    calls = spawned(monkeypatch)
    with git_reader.reading_objects():
        reader = git_reader.RevisionReader.open("HEAD", start=git_repo)
        assert reader.tree().read(path.name) == b"first"
        batches = sum(args == ("cat-file", "--batch") for args in calls)
        with git_reader.reading_objects():
            again = git_reader.RevisionReader.open("HEAD", start=git_repo)
            assert again.tree().read(path.name) == b"first"
        assert sum(args == ("cat-file", "--batch") for args in calls) == batches
        path.write_bytes(b"second")
        commit(git_repo, "changed head")
        latest = git_reader.RevisionReader.open("HEAD", start=git_repo)
        assert latest.tree().read(path.name) == b"second"
        assert reader.tree().read(path.name) == b"first"
    batches = sum(args == ("cat-file", "--batch") for args in calls)
    with git_reader.reading_objects():
        assert git_reader.RevisionReader.open("HEAD", start=git_repo).tree().read(path.name) == b"second"
    assert sum(args == ("cat-file", "--batch") for args in calls) > batches


def test_failed_object_reads_are_not_remembered(git_repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (git_repo / "saved.yml").write_bytes(b"saved")
    commit(git_repo, "recoverable object")
    original = RealRepo.try_run
    failures = [True]

    def unavailable(self: RealRepo, cwd: Path, *args: str, **kwargs: Unpack[TryRun]) -> Done:
        if args == ("cat-file", "--batch") and failures:
            failures.pop()
            return Done(128, b"", "fatal: temporarily unavailable object")
        return original(self, cwd, *args, **kwargs)

    monkeypatch.setattr(RealRepo, "try_run", unavailable)
    with git_reader.reading_objects():
        reader = git_reader.RevisionReader.open("HEAD", start=git_repo)
        with pytest.raises(GitUnavailable, match="temporarily unavailable object"):
            reader.tree().read("saved.yml")
        assert reader.tree().read("saved.yml") == b"saved"


def test_overlapping_object_batches_reuse_bytes_and_refresh_between_operations(git_repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("one", "two"):
        (git_repo / name).write_bytes(name.encode())
    commit(git_repo, "two objects")
    calls = spawned(monkeypatch)
    with git_reader.reading_objects():
        reader = git_reader.RevisionReader.open("HEAD", start=git_repo)
        assert reader.tree().read_many(["one", "two"]) == {"one": b"one", "two": b"two"}
        batches = calls.count(("cat-file", "--batch"))
        assert reader.tree().read_many(["two", "one"]) == {"two": b"two", "one": b"one"}
        assert reader.tree().read("two") == b"two"
        assert calls.count(("cat-file", "--batch")) == batches
    (git_repo / "two").write_bytes(b"new")
    commit(git_repo, "new object")
    with git_reader.reading_objects():
        assert git_reader.RevisionReader.open("HEAD", start=git_repo).tree().read("two") == b"new"
    assert reader.tree().read("two") == b"two"
