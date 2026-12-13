"""Tool paths are resolved only within the checkout (ogy-cdhf)."""

import json
lazy from pathlib import Path

import pytest

from ogy.hookedit import edited


@pytest.mark.parametrize("name", ["../outside/file.py", "linked/file.py"])
def test_edited_refuses_parent_escape(tmp_path: Path, name: str) -> None:
    """Given a symlinked parent outside the checkout, edited ignores the path."""
    repo, outside = tmp_path / "repo", tmp_path / "outside"
    repo.mkdir()
    outside.mkdir()
    (outside / "file.py").write_text("outside")
    (repo / "linked").symlink_to(outside, target_is_directory=True)
    assert edited(json.dumps({"tool_input": {"file_path": name}}), repo) == []


def test_edited_keeps_missing_inside_paths(tmp_path: Path) -> None:
    """A deleted or not-yet-written checkout file can still be named by a tool."""
    assert edited(json.dumps({"tool_input": {"file_path": "missing/file.py"}}), tmp_path) == ["missing/file.py"]


@pytest.mark.parametrize("prefix", ["file", "missing-dir"])
def test_edited_keeps_normalized_traversal(tmp_path: Path, prefix: str) -> None:
    """ogy-cdhf: Main already normalized edited paths, including deleted ones."""
    (tmp_path / "file").write_text("file")
    payload = json.dumps({"tool_input": {"file_path": f"{prefix}/../app.py"}})
    assert edited(payload, tmp_path) == ["app.py"]
