"""Commit lookup boundaries: ogy-cdhf present, absent and failed-command scenarios."""

from contextlib import nullcontext
lazy from pathlib import Path

import pytest
from git_porcelain import GitUnavailable, RealRepo
from git_porcelain.real import Done
from tools.ogy_beads import tip

from ogy import config, hooks, moved, target

SHA = "a" * 40


@pytest.mark.parametrize("site", ["landed", "moved", "pushed", "tip"])
@pytest.mark.parametrize("state", ["present", "absent", "failed"])
def test_commit_probe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, site: str, state: str) -> None:
    """Given a lookup outcome, each boundary keeps its own absence policy."""
    monkeypatch.setattr(config, "land", lambda _: "main")

    def command(self: RealRepo, path: Path, *args: str, **kwargs: object) -> Done:
        if "--symbolic-full-name" in args:
            return Done(1, b"", "no upstream")
        if args[0] != "rev-parse":
            return Done(0, b"", "")
        if state == "present":
            return Done(0, SHA.encode(), "")
        return Done(128, b"", "fatal: Needed a single revision" if state == "absent" else "fatal: broken repository")

    monkeypatch.setattr(RealRepo, "try_run", command)
    with pytest.raises(GitUnavailable, match="git rev-parse exited 128: fatal: broken repository") if state == "failed" else nullcontext():
        if site == "landed":
            assert target.landed(tmp_path) == ("refs/remotes/origin/main" if state == "present" else "main")
        elif site == "moved":
            finder = moved.Finder(tmp_path, lambda path, rev=None: None, list)
            assert finder.touched(SHA).how == ("" if state == "present" else f"its captured commit {SHA} is gone")
        elif site == "pushed":
            (update,) = hooks.pushed(tmp_path, f"refs/heads/main {SHA} refs/heads/main {SHA}")
            assert update.base == (SHA if state == "present" else None)
        else:
            assert tip(tmp_path, "main") == (SHA if state == "present" else "")


@pytest.mark.parametrize("site", ["moved", "tip"])
def test_option_like_revision_surfaces_validation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, site: str) -> None:
    """Typed lookup refuses option-like revisions instead of treating them as absent."""
    monkeypatch.setattr(config, "land", lambda _: "main")
    with pytest.raises(ValueError, match="revision must not start"):
        if site == "moved":
            moved.Finder(tmp_path, lambda path, rev=None: None, list).touched("--bad")
        else:
            tip(tmp_path, "--bad")
