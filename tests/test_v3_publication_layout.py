"""Publication preserves base identity across direct and entries layouts (ogy-hn7vi)."""

from pathlib import Path
from shutil import copytree

import any_yaml
import pytest
from tests.test_v3_writer import contents, creates

from ogy.v3 import publication
from ogy.v3.cli import run
from ogy.v3.publication import publish
from ogy.v3.publication_journal import journal_path
from ogy.v3.snapshot import base_path, load
from ogy.v3.storage_lock import lock_home, working_root
lazy from ogy.v3.model import Value


def retain_before_envelope(root, batch, tmp_path, monkeypatch):
    """Reinstate the disk image observed immediately before the envelope install."""
    saved = tmp_path / "crash-image"
    journal = journal_path(root)
    evidence = []
    replace = publication.atomic_replace_bytes

    def interrupt(path, data):
        if path == base_path(root):
            copytree(root, saved)
            evidence.append(journal.read_bytes())
            message = "simulated stop before envelope install"
            raise OSError(message)
        return replace(path, data)

    with monkeypatch.context() as patch:
        patch.setattr(publication, "atomic_replace_bytes", interrupt)
        assert run(["put", str(root), "--file", str(batch)]) == 3
    assert len(evidence) == 1
    copytree(saved, root, dirs_exist_ok=True)
    journal.write_bytes(evidence[0])
    return journal


@pytest.mark.parametrize("pending", [False, True], ids=["live-parent", "parent-before-envelope"])
def test_child_publication_cannot_conceal_unmarked_parent(tmp_path, monkeypatch, capsys, pending):
    """ogy-hn7vi: Child put refuses before mutation, preserving parent facts and pending recovery."""
    root = tmp_path / "facts"
    monkeypatch.setenv("OGY_V3_LOCK_HOME", str(tmp_path / "locks"))
    (root / "area").mkdir(parents=True)
    (root / "area/work.yml").write_text("kind: area\nid: work\narea: work\nsays: Work.\n")
    batch = tmp_path / "side.yml"
    any_yaml.replace(
        batch, {"members": [{"address": "area/side", "create": {"area": "side", "says": "Side."}}], "inspection": {"absent": ["area/side"]}}
    )
    journal = retain_before_envelope(root, batch, tmp_path, monkeypatch) if pending else None
    entries = root / "entries"
    entries.mkdir()
    other = tmp_path / "other.yml"
    any_yaml.replace(
        other,
        {"members": [{"address": "area/other", "create": {"area": "other", "says": "Other."}}], "inspection": {"absent": ["area/other"]}},
    )
    before = contents(root)
    journals = {path: path.read_bytes() for path in lock_home().glob("*.undo")}
    capsys.readouterr()
    assert run(["put", str(entries), "--file", str(other)]) == 3
    output = capsys.readouterr().out
    assert str(root) in output and str(entries) in output
    assert "parent" in output and "base documents" in output
    assert contents(root) == before
    assert {path: path.read_bytes() for path in lock_home().glob("*.undo")} == journals
    assert not (root / "base.yml").exists()
    assert run(["show", "area/work", str(root)]) == 0
    assert run(["check", str(root)]) == 0
    if journal is not None:
        assert not journal.exists()
        assert run(["show", "area/side", str(root)]) == 4


@pytest.mark.parametrize("surroundings", ["fresh", "project", "sibling", "kb", "fixture"])
def test_entries_publication_keeps_unrelated_surroundings(tmp_path, monkeypatch, surroundings):
    """ogy-hn7vi: Only the envelope parent matters; normal project and KB layouts remain writable."""
    monkeypatch.setenv("OGY_V3_LOCK_HOME", str(tmp_path / "locks"))
    parent = tmp_path / "project/docs/kb"
    parent.mkdir(parents=True)
    root = parent / "entries"
    if surroundings == "project":
        (parent / "README.md").write_text("Project documentation.")
        (parent / "settings.json").write_text("{}")
        (parent / "notes.yaml").write_text("project: unrelated\n")
        (parent / "project.yml").write_text("project: unrelated\n")
    elif surroundings == "sibling":
        sibling = tmp_path / "project/other/entries"
        batch = tmp_path / "sibling.yml"
        any_yaml.replace(batch, creates())
        assert run(["put", str(sibling), "--file", str(batch)]) == 0
    elif surroundings == "kb":
        for area in ("constitution", "product", "software", "built"):
            (parent / area).mkdir()
        root = parent / "software/storage/entries"
    elif surroundings == "fixture":
        copytree(Path(__file__).parent / "fixtures/v3/pet-shop", root)
    before = contents(parent)
    batch = tmp_path / "batch.yml"
    any_yaml.replace(
        batch,
        {"members": [{"address": "area/other", "create": {"area": "other", "says": "Other."}}], "inspection": {"absent": ["area/other"]}},
    )
    assert run(["put", str(root), "--file", str(batch)]) == 0
    assert run(["show", "area/other", str(root)]) == 0
    assert working_root(root) == root
    after = contents(parent)
    assert all(after[path] == value for path, value in before.items())


@pytest.mark.parametrize("residue", [False, True], ids=["empty", "atomic-temp"])
def test_first_publication_refuses_ambiguous_layout_without_mutation(tmp_path, monkeypatch, capsys, residue):
    """ogy-hn7vi: Given direct facts beside entries/, refuse before writing and keep reads usable."""
    root = tmp_path / "facts"
    monkeypatch.setenv("OGY_V3_LOCK_HOME", str(tmp_path / "locks"))
    (root / "area").mkdir(parents=True)
    (root / "area/work.yml").write_text("kind: area\nid: work\narea: work\nsays: Work.\n")
    entries = root / "entries"
    entries.mkdir()
    if residue:
        (entries / ".side.yml.interrupted.tmp").write_bytes(b"incomplete atomic write")
    batch = tmp_path / "batch.yml"
    any_yaml.replace(
        batch,
        {
            "members": [{"address": "term/side", "create": {"area": "work", "says": "A meaning."}}],
            "inspection": {"absent": ["term/side"]},
        },
    )
    assert run(["show", "area/work", str(root)]) == 0
    assert run(["check", str(root)]) == 0
    # Naming the empty child cannot select the direct base's existing facts.
    assert run(["show", "area/work", str(entries)]) == 4
    capsys.readouterr()
    before = contents(root)
    journals = []
    retain = publication.retain_undo

    def observe_journal(*args, **kwargs):
        journals.append(args[0])
        return retain(*args, **kwargs)

    monkeypatch.setattr(publication, "retain_undo", observe_journal)
    assert run(["put", str(root), "--file", str(batch)]) == 3
    output = capsys.readouterr().out
    assert str(root) in output and "ambiguous layout" in output
    assert "remove it only if it is empty or holds only temporary atomic-write residue" in output
    assert "otherwise move it aside" in output
    assert contents(root) == before
    assert journals == []
    assert not list(lock_home().glob("*.undo"))
    assert run(["show", "area/work", str(root)]) == 0
    assert run(["check", str(root)]) == 0
    other_batch = tmp_path / "other.yml"
    any_yaml.replace(other_batch, creates())
    assert run(["put", str(tmp_path / "other"), "--file", str(other_batch)]) == 0
    assert contents(root) == before
    if residue:
        (entries / ".side.yml.interrupted.tmp").unlink()
    entries.rmdir()
    assert run(["put", str(root), "--file", str(batch)]) == 0
    assert run(["show", "term/side", str(root)]) == 0


@pytest.mark.parametrize(
    ("layout", "existing", "marked"),
    [("facts", True, False), ("entries", False, False), ("entries", True, False), ("entries", True, True)],
    ids=["direct-first", "entries-created", "entries-argument", "entries-marked"],
)
def test_publication_preserves_root_identity_in_normal_layouts(tmp_path, monkeypatch, capsys, *, layout, existing, marked):
    """ogy-hn7vi: Both layouts retain their locked identity on first and later publication."""
    root = tmp_path / layout
    monkeypatch.setenv("OGY_V3_LOCK_HOME", str(tmp_path / "locks"))
    if existing:
        (root / "area").mkdir(parents=True)
        (root / "area/work.yml").write_text("kind: area\nid: work\narea: work\nsays: Work.\n")
    if marked:
        base_path(root).write_text("format: ogy-v3\nconstitution: area/constitution\n")
    batch = tmp_path / "batch.yml"
    any_yaml.replace(
        batch,
        {
            "members": [{"address": "term/side", "create": {"area": "work", "says": "A meaning."}}],
            "inspection": {"absent": ["term/side"]},
        }
        if existing
        else creates(),
    )
    assert run(["put", str(root), "--file", str(batch)]) == 0
    capsys.readouterr()
    assert working_root(root) == root
    assert base_path(root).is_file()
    assert not list(lock_home().glob("*.undo"))
    assert run(["show", "area/work", str(root)]) == 0


@pytest.mark.parametrize("marked", [False, True])
def test_publication_refuses_to_create_a_directory_that_would_change_layout(tmp_path, monkeypatch, marked):
    """ogy-hn7vi: Planned directories count in the post-publication layout, too."""
    root = tmp_path / "facts"
    root.mkdir()
    monkeypatch.setenv("OGY_V3_LOCK_HOME", str(tmp_path / "locks"))
    envelope: Value = {"format": "ogy-v3", "constitution": "area/constitution"}
    if marked:
        any_yaml.replace(base_path(root), envelope)
    changes: dict[Path, Value] = {root / "entries/term/side.yml": {"kind": "term", "id": "side"}}
    if not marked:
        changes[base_path(root)] = envelope
    before = contents(root)
    with pytest.raises(ValueError, match="ambiguous layout"):
        publish(root, changes, set(), lambda: load(root))
    assert contents(root) == before
    assert not (root / "entries").exists()
    assert not lock_home().exists()
