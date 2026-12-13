"""Checkout evidence paths cannot traverse outside their repository (ogy-cdhf)."""

lazy from pathlib import Path

import pytest

from ogy import cli
from ogy.source import WorktreeSource


@pytest.mark.parametrize("name", ["parent", "linked/file.py", "missing/file.py"])
def test_checkout_evidence_refuses_parent_escape_and_missing(repo: Path, name: str) -> None:
    """Given an outside parent link or missing file, no evidence is read or counted."""
    outside = repo.with_name(repo.name + "-outside")
    outside.mkdir()
    (outside / "file.py").write_text("outside")
    (repo / "linked").symlink_to(outside, target_is_directory=True)
    name = f"../{outside.name}/file.py" if name == "parent" else name
    source = WorktreeSource(repo, "docs/kb")
    before = source.reads
    assert source.repo_file(name) is None
    assert source.reads == before


def test_historical_evidence_ignores_checkout_symlink(repo: Path) -> None:
    """A historical path is read from Git even when its checkout counterpart escapes."""
    original = (repo / "app.py").read_text()
    outside = repo.with_name(repo.name + "-outside.py")
    outside.write_text("outside")
    (repo / "app.py").unlink()
    (repo / "app.py").symlink_to(outside)
    source = WorktreeSource(repo, "docs/kb")
    assert source.repo_file("app.py") is None
    assert source.repo_file("app.py", "HEAD") == original


@pytest.mark.parametrize("prefix", ["ogy.yml", "missing-dir", "directory"])
def test_anchors_preserves_filesystem_path_traversal(repo: Path, prefix: str) -> None:
    """ogy-cdhf: Given file/.. or missing/.., anchors refuses; directory/.. still reads."""
    (repo / "README.md").write_text("# Read me\n")
    (repo / "directory").mkdir()
    source = WorktreeSource(repo, "docs/kb")
    name = f"{prefix}/../README.md"
    assert source.repo_file(name) == ("# Read me\n" if prefix == "directory" else None)
    assert source.reads == (1 if prefix == "directory" else 0)
    code, lines = cli.run(["--repo", str(repo), "anchors", name])
    assert code == (cli.OK if prefix == "directory" else cli.NOT_FOUND), lines
