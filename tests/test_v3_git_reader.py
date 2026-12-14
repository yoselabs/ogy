"""Immutable revision inspection and the single v3 Git boundary."""

import ast
import os
from pathlib import Path
from shutil import copytree

import any_yaml
import pytest
from git_porcelain import run_git, unsafe_repo_path
from tests.conftest import commit
from tests.test_hooks import _spawned
from tests.test_removed import make, ok

from ogy import removed
from ogy.v3 import git_reader
from ogy.v3.cli import run
from ogy.v3.snapshot import load


@pytest.mark.parametrize("replacement", ["commit", "tree", "blob"])
def test_replacement_objects_cannot_change_explicit_snapshots(repo, monkeypatch, replacement):
    """ogy-kmhq, ogy-ss29 D1: Real replacement refs cannot rewrite a selected snapshot."""
    monkeypatch.chdir(repo)
    monkeypatch.delenv("GIT_NO_REPLACE_OBJECTS", raising=False)
    root = repo / "entries"
    copytree(Path(__file__).parent / "fixtures/v3/pet-shop", root)
    path = root / "parameter/hold.yml"
    original = commit(repo, "original policy")
    data = any_yaml.load_plain(path.read_text())
    assert isinstance(data, dict) and data["value"] == 3
    data["value"] = 5
    any_yaml.replace(path, data)
    changed = commit(repo, "replacement policy")
    suffix = {"commit": "", "tree": "^{tree}", "blob": ":entries/parameter/hold.yml"}[replacement]
    objects = [run_git(repo, "rev-parse", revision + suffix, ambient=os.environ).strip() for revision in (original, changed)]
    run_git(repo, "replace", *objects, ambient=os.environ)
    forged = any_yaml.load_plain(run_git(repo, "show", f"{original}:entries/parameter/hold.yml", ambient=os.environ))
    assert isinstance(forged, dict) and forged["value"] == 5
    snapshot = load(root, revision=original)
    assert not snapshot.errors
    assert snapshot.entries["parameter/hold"].value("value") == 3
    assert "GIT_NO_REPLACE_OBJECTS" not in os.environ


def test_revision_check_batches_pet_shop_within_twelve_git_calls(monkeypatch, capsys):
    """Given committed pet-shop entries, checking HEAD batches ancestor validation and blobs."""
    project = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(project)
    calls = _spawned(monkeypatch)
    assert run(["check", "tests/fixtures/v3/pet-shop", "--rev", "HEAD"]) == 0
    assert "snapshot:" in capsys.readouterr().out
    # Main used five calls; shelf's ancestor validation adds seven for this fixture's depth.
    assert len(calls) <= 12, calls


@pytest.mark.parametrize("homes", [(), ("product/shop",), ("product/shop", "product/other")])
def test_revision_check_batches_ledgers_without_calls_per_area(repo, monkeypatch, capsys, homes):
    """ogy-sr30: Ledgers in two areas cost only their extra tree depth."""
    root = repo / "tests/fixtures/v3/pet-shop"
    copytree(Path(__file__).parent / "fixtures/v3/pet-shop", root)
    for home in homes:
        removed.append(root, home, make(f"{home}/term/former-{home.rsplit('/', 1)[-1]}"), ok)
    commit(repo, "batched area ledgers")
    monkeypatch.chdir(repo)
    calls = _spawned(monkeypatch)
    assert run(["check", str(root), "--rev", "HEAD"]) == 0
    assert "snapshot:" in capsys.readouterr().out
    # Calls = 6 fixed + max repository-relative file components: 12 without ledgers, 13 with one or two.
    # Shelf batches ancestor trees per depth; another area at the same depth adds no call.
    assert len(calls) == 12 + bool(homes), calls


@pytest.mark.parametrize("name", ["back\\slash.yml", "new\nline.yml", "x" * 256 + ".yml"])
def test_revision_check_refuses_shelf_unsafe_entry_paths(monkeypatch, capsys, name):
    """Historical entry names inherit shelf's refusals, including names no checkout can hold."""
    project = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(project)
    original = git_reader.RealRepo.tree

    def tree_with_unsafe_entry(self, revision):
        tree = original(self, revision)
        assert tree is not None
        files = dict(tree.files)
        files[f"tests/fixtures/v3/pet-shop/area/{name}"] = next(iter(files.values()))
        return git_reader.Tree(tree.sha, lambda: files, tree.read)

    monkeypatch.setattr(git_reader.RealRepo, "tree", tree_with_unsafe_entry)
    assert run(["check", "tests/fixtures/v3/pet-shop", "--rev", "HEAD"]) == 3
    output = capsys.readouterr().out
    assert output.startswith("R1 ")
    assert unsafe_repo_path(f"tests/fixtures/v3/pet-shop/area/{name}") in output


def test_revision_inspection_refuses_cwd_inside_git_directory(repo, monkeypatch):
    """ogy-az1i: An absolute snapshot target cannot bypass checkout discovery from .git."""
    entry = repo / "entries/area/constitution.yml"
    entry.parent.mkdir(parents=True)
    entry.write_text("kind: area\nid: constitution\narea: constitution\n")
    (repo / "guide.md").write_text("# Saved\n")
    commit(repo, "inspection from metadata")
    monkeypatch.chdir(repo / ".git")
    snapshot = load(repo / "entries", revision="HEAD")
    assert not snapshot.entries
    assert len(snapshot.errors) == 1
    assert "must be run in a work tree" in snapshot.errors[0].text


def test_revision_snapshot_accepts_256_byte_repository_path(repo, monkeypatch):
    """ogy-az1i: Snapshot entry reads retain main's acceptance beyond the source path limit."""
    suffix = "entries/area/constitution.yml"
    prefix = "x" * (256 - len(suffix) - 1)
    entry = repo / prefix / suffix
    assert len(entry.relative_to(repo).as_posix().encode()) == 256
    entry.parent.mkdir(parents=True)
    entry.write_text("kind: area\nid: constitution\narea: constitution\n")
    sha = commit(repo, "long snapshot path")
    monkeypatch.chdir(repo)
    snapshot = load(entry.parent.parent, revision="HEAD")
    assert not snapshot.errors
    assert "area/constitution" in snapshot.entries
    assert snapshot.context.revision == sha


def git_access(source):
    forbidden = {"git_porcelain", "subprocess", "git", "pygit2", "dulwich"}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names if alias.name.split(".")[0] in forbidden)
        elif isinstance(node, ast.ImportFrom) and node.module and node.module.split(".")[0] in forbidden:
            yield node.module
        elif isinstance(node, ast.Call):
            name = ast.unparse(node.func)
            if name.endswith((".system", ".popen", ".run_git", ".try_git", ".try_run", ".run")):
                yield name
            if any(
                isinstance(arg, ast.Constant) and isinstance(arg.value, str) and arg.value.split(".")[0] in forbidden
                for arg in ast.walk(node)
            ):
                yield name


def test_git_access_stays_in_adapter():
    """ogy-az1i: Every v3 Git import and raw access belongs to one adapter."""
    adapter = Path("src/ogy/v3/git_reader.py")
    violations = {str(path): list(git_access(path.read_text())) for path in adapter.parent.rglob("*.py") if path != adapter}
    assert not {name: calls for name, calls in violations.items() if calls}


@pytest.mark.parametrize(
    "source",
    [
        "import git_porcelain as gp",
        "from git_porcelain import RealRepo",
        "import subprocess as sp",
        "os.system('git show HEAD')",
        "capture(['git', 'show', 'HEAD'])",
        "repository.try_run(root, 'show', 'HEAD')",
        "repository.run(root, 'show', 'HEAD')",
        "__import__('git_porcelain')",
    ],
)
def test_git_access_guard_detects_bypasses(source):
    assert list(git_access(source))


@pytest.mark.parametrize("mode", ["100644", "100755", "120000"])
def test_snapshot_reads_regular_committed_files_in_whitespace_root(repo, monkeypatch, mode):
    """ogy-az1i: Real Git modes and whitespace inside a root retain main's behavior."""
    root = repo.rename(repo.with_name(f"{repo.name} with spaces"))
    monkeypatch.chdir(root)
    entry = root / "entries/area/constitution.yml"
    entry.parent.mkdir(parents=True)
    entry.write_text("kind: area\nid: constitution\narea: constitution\n")
    guide = root / "guide.md"
    guide.write_text("# Saved\n")
    if mode == "120000":
        target = root / "target"
        entry.rename(target)
        entry.symlink_to(target)
        guide.unlink()
        guide.symlink_to(target)
    elif mode == "100755":
        entry.chmod(0o755)
        guide.chmod(0o755)
    sha = commit(root, "inspection modes")
    nested = root / "nested"
    nested.mkdir()
    monkeypatch.chdir(nested)
    snapshot = load(entry.parent.parent, revision=sha)
    if mode == "120000":
        assert snapshot.errors and "not a regular blob" in snapshot.errors[0].text
    else:
        assert not snapshot.errors
        assert "area/constitution" in snapshot.entries
    assert snapshot.context.revision == sha
    assert run_git(root, "rev-parse", "HEAD", ambient=os.environ).strip() == sha
