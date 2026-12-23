"""Revision reads use the single entries layout without consulting the checkout."""

import os
from pathlib import Path
from shutil import copytree

import pytest
from tests.conftest import commit
from tests.storage.test_v3_git_reader import blob_batches
from tests.write.test_v3_publication_layout import area_batch

from ogy.adapters.cli import run
from ogy.storage.publication_journal import UndoImage, UndoRecord, retain_undo
from ogy.storage.snapshot import load


@pytest.mark.parametrize("shape", ["envelope", "markerless", "history"])
@pytest.mark.parametrize("spelling", ["facts", "facts/entries"])
def test_direct_revision_refused_before_blob_reads(git_repo, monkeypatch, capsys, shape, spelling):
    base = git_repo / "facts"
    folder = base / ("history/events" if shape == "history" else "area")
    folder.mkdir(parents=True)
    (folder / "work.yml").write_text("kind: area\nid: work\narea: work\nsays: Work.\n")
    if shape == "envelope":
        (base / "base.yml").write_text("format: ogy-v3\nconstitution: area/work\n")
    commit(git_repo, "legacy direct snapshot")
    monkeypatch.chdir(git_repo)
    batches = blob_batches(monkeypatch)
    assert run(["check", spelling, "--repo", str(git_repo), "--rev", "HEAD"]) == 3
    output = capsys.readouterr().err
    assert str(base / "entries") in output
    assert "move" in output or "create" in output
    assert batches == []


@pytest.mark.parametrize("spelling", ["facts", "facts/entries"])
def test_revision_base_alias_and_diff_ignore_checkout_links(git_repo, monkeypatch, capsys, spelling):
    root = git_repo / "facts/entries"
    copytree(Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries", root)
    earlier = commit(git_repo, "first entries snapshot")
    entry = root / "parameter/hold.yml"
    before = entry.read_text()
    entry.write_text(before.replace("value: 3", "value: 4"))
    commit(git_repo, "second entries snapshot")
    root.rename(git_repo / "saved-entries")
    root.symlink_to(git_repo / "missing-checkout", target_is_directory=True)
    monkeypatch.chdir(git_repo)
    snapshot = load(Path(spelling), revision="HEAD", repository=git_repo)
    assert not snapshot.errors
    assert snapshot.storage_root == root
    assert "parameter/hold" in snapshot.entries
    assert run(["show", spelling, "--repo", str(git_repo), "--rev", "HEAD", "--view", "diff", "--against", earlier]) == 0
    output = capsys.readouterr().out
    assert "# since:" in output and "parameter/hold" in output


def test_selected_fifo_is_refused_without_opening(tmp_path, monkeypatch, capsys):
    root = tmp_path / "facts/entries"
    (root / "area").mkdir(parents=True)
    document = root / "area/work.yml"
    os.mkfifo(document)
    opening = Path.open

    def guarded(path, *args, **kwargs):
        assert path != document, "selected FIFO was opened"
        return opening(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded)
    assert run(["check", str(root)]) == 3
    assert "not a regular file" in capsys.readouterr().err


def test_recovery_refuses_sibling_destination(tmp_path, capsys):
    root = tmp_path / "facts/entries"
    copytree(Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries", root)
    sibling = root.parent / "unrelated.yml"
    sibling.write_bytes(b"independent sibling")
    record = UndoRecord({sibling: UndoImage((b"old sibling", 0o644), None)}, set(), set(), {}, set())
    retain_undo(root, record)
    assert run(["check", str(root)]) == 3
    assert "outside canonical base" in capsys.readouterr().err
    assert sibling.read_bytes() == b"independent sibling"


@pytest.mark.parametrize("spelling", ["base", "root", "ancestor"])
def test_dangling_storage_links_never_bootstrap_their_targets(tmp_path, capsys, spelling):
    base = tmp_path / "facts"
    base.mkdir()
    missing = tmp_path / "missing"
    if spelling == "ancestor":
        alias = tmp_path / "alias"
        alias.symlink_to(missing, target_is_directory=True)
        requested = alias / "child"
    else:
        (base / "entries").symlink_to(missing, target_is_directory=True)
        requested = base if spelling == "base" else base / "entries"
    batch = area_batch(tmp_path / "batch.yml", "work")
    assert run(["put", str(requested), "--file", str(batch)]) == 3
    output = capsys.readouterr().err
    assert "symlink" in output or "cannot be inspected" in output
    assert not missing.exists()
    assert not (base / "base.yml").exists()
