"""The cached seed bases keep the context each test built in: inside a repository, in an empty folder, at an absent path."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.snapshot_templates import copy_template

if TYPE_CHECKING:
    from pathlib import Path


def make(counter: list[tuple[str, bool, bool]]):
    def build(root: Path, variant: str) -> None:
        counter.append((variant, root.exists(), (root.parent / ".git").exists()))
        root.mkdir(parents=True, exist_ok=True)
        (root / "a.yml").write_text("a: 1\n")

    return build


def test_a_destination_in_a_repository_is_built_for_real_each_time(git_repo: Path) -> None:
    calls: list[tuple[str, bool, bool]] = []
    build = make(calls)
    for name in ("one", "two"):
        (git_repo / name).mkdir()  # the parent exists: only the repository decides
        copy_template(git_repo / name / "facts", build, "inside")
        assert (git_repo / name / "facts/a.yml").read_text() == "a: 1\n"
    assert len(calls) == 2


def test_an_existing_empty_folder_and_an_absent_path_each_get_an_image_built_in_that_state(tmp_path: Path) -> None:
    calls: list[tuple[str, bool, bool]] = []
    existing = tmp_path / "existing" / "facts"
    existing.mkdir(parents=True)
    build = make(calls)
    (tmp_path / "absent").mkdir()  # the parent exists: only the destination's own state decides
    copy_template(existing, build, "state-test")
    copy_template(tmp_path / "absent" / "facts", build, "state-test")
    again = tmp_path / "again" / "facts"
    again.mkdir(parents=True)
    copy_template(again, build, "state-test")  # a second empty folder reuses the image: no third build
    assert [(exists, git) for _, exists, git in calls] == [(True, False), (False, False)]
    assert (existing / "a.yml").read_bytes() == (tmp_path / "absent/facts/a.yml").read_bytes() == (again / "a.yml").read_bytes()


def test_a_destination_whose_parent_does_not_exist_is_built_for_real_each_time(tmp_path: Path) -> None:
    calls: list[tuple[str, bool, bool]] = []
    build = make(calls)
    for name in ("one", "two"):
        copy_template(tmp_path / name / "inner" / "facts", build, "no-parent")
        assert (tmp_path / name / "inner/facts/a.yml").read_text() == "a: 1\n"
    assert len(calls) == 2
