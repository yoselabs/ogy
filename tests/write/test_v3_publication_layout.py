"""Publication preserves one entries layout and unrelated sibling data."""

import os
from pathlib import Path
from shutil import copytree

import any_yaml
import pytest
from tests.events.test_v3_history import event
from tests.write.test_v3_writer import contents, creates, edit

from ogy.adapters.cli import run
from ogy.review.inspections import fingerprint
from ogy.storage.snapshot import base_path, load
from ogy.storage.storage import read_baseline
from ogy.storage.storage_lock import lock_home, working_root
from ogy.write.writer import save_batch
lazy from ogy.entries.model import Value


@pytest.mark.parametrize("surroundings", ["fresh", "project", "sibling", "kb", "fixture"])
def test_entries_publication_keeps_unrelated_surroundings(tmp_path, monkeypatch, surroundings):
    """ogy-hn7vi: Only the envelope parent matters; normal project and KB layouts remain writable."""
    monkeypatch.setenv("OGY_V3_LOCK_HOME", str(tmp_path / "locks"))
    parent = tmp_path / "project/docs/kb"
    parent.mkdir(parents=True)
    root = parent / "entries"
    if surroundings == "project":
        (parent / "README.md").write_text("Project documentation.")
        (parent / "compose.yml").write_text("services: {}\n")
        (parent / ".github/workflows").mkdir(parents=True)
        (parent / ".github/workflows/check.yml").write_text("jobs: {}\n")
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
        copytree(Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries", root)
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


@pytest.mark.parametrize(
    ("layout", "existing", "marked"),
    [("entries", False, False), ("entries", True, False), ("entries", True, True)],
    ids=["entries-created", "entries-argument", "entries-marked"],
)
def test_publication_preserves_root_identity_in_normal_layouts(tmp_path, monkeypatch, capsys, *, layout, existing, marked):
    """ogy-hn7vi: Document roots retain their locked identity on first and later publication."""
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


def area_batch(path, identity):
    any_yaml.replace(
        path,
        {
            "members": [{"address": f"area/{identity}", "create": {"area": identity, "says": identity}}],
            "inspection": {"absent": [f"area/{identity}"]},
        },
    )
    return path


def withdrawal(snapshot):
    return {
        "members": [{"address": "parameter/duration", "withdraw": {"reason": "Retire draft."}}],
        "inspection": {"targets": [{"address": "parameter/duration", "seen": fingerprint(snapshot.entries["parameter/duration"].data)}]},
    }


def test_sibling_base_named_yaml_does_not_block_entries_publication(tmp_path):
    """ogy-hn7vi: Given two sibling bases, all three dispatcher puts succeed."""
    root = tmp_path / "repo/entries"
    assert run(["put", str(root), "--file", str(area_batch(tmp_path / "work.yml", "work"))]) == 0
    assert run(["put", str(root.parent / "config.yml"), "--file", str(area_batch(tmp_path / "other.yml", "other"))]) == 0
    assert run(["put", str(root), "--file", str(area_batch(tmp_path / "side.yml", "side"))]) == 0
    assert run(["show", "area/work", str(root)]) == 0
    assert run(["show", "area/other", str(root.parent / "config.yml")]) == 0


@pytest.mark.parametrize(
    "surroundings",
    [
        "history-link",
        "dangling-yaml",
        "unreadable",
        "flow-base",
        "config",
        "actor-config",
        "term-config",
        "empty-history",
        "events-base",
        "content-base",
    ],
)
@pytest.mark.parametrize("operation", ["edit", "withdraw", "history-only"])
def test_established_entries_ignores_unrelated_siblings(tmp_path, monkeypatch, surroundings, operation):
    """ogy-hn7vi: Unrelated sibling links and unreadable trees cannot block later saves."""
    root = tmp_path / "repo/entries"
    batch = tmp_path / "batch.yml"
    any_yaml.replace(batch, creates())
    assert run(["put", str(root), "--file", str(batch)]) == 0
    baseline = read_baseline(root)
    unrelated = root.parent / "parameter"
    if surroundings == "history-link":
        (root.parent / "history").symlink_to(tmp_path / "unrelated", target_is_directory=True)
    elif surroundings == "dangling-yaml":
        (root.parent / "dangling.yml").symlink_to(tmp_path / "missing")
    elif surroundings == "flow-base":
        assert run(["put", str(root.parent / "flow"), "--file", str(area_batch(tmp_path / "side.yml", "side"))]) == 0
    elif surroundings == "config":
        (root.parent / "flow").mkdir()
        (root.parent / "flow/build.yml").write_text("project: config\n")
    elif surroundings in {"actor-config", "term-config"}:
        relative = "actor/user.yml" if surroundings == "actor-config" else "term/en.yml"
        path = root.parent / relative
        path.parent.mkdir()
        path.write_text("project: config\n")
    elif surroundings in {"events-base", "content-base"}:
        sibling = "history/events" if surroundings == "events-base" else "history/content"
        assert run(["put", str(root.parent / sibling), "--file", str(area_batch(tmp_path / "side.yml", "side"))]) == 0
    elif surroundings == "empty-history":
        (root.parent / "history/events").mkdir(parents=True)
    else:
        unrelated.mkdir()
    scandir = os.scandir

    def listing(path):
        if not isinstance(path, int) and Path(path) == unrelated and surroundings == "unreadable":
            message = "injected unreadable unrelated kind directory"
            raise PermissionError(message)
        return scandir(path)

    monkeypatch.setattr(os, "scandir", listing)
    if operation == "history-only":
        ref = fingerprint(baseline.snapshot.entries["parameter/duration"].data)
        transition = event("put", {"parameter/duration": ref}, {"parameter/duration": ref})
        assert save_batch(root, baseline, {"members": []}, events={"side-history": transition}).can_save
        assert "side-history" in load(root).history.events
    else:
        any_yaml.replace(batch, edit(baseline.snapshot, 3) if operation == "edit" else withdrawal(baseline.snapshot))
        assert run(["put", str(root), "--file", str(batch)]) == 0
        assert run(["show", "parameter/duration", str(root)]) == 0  # the entry, or the kept copy of the withdrawn one
    assert run(["show", "area/work", str(root)]) == 0


@pytest.mark.parametrize("group", ["events", "content"])
def test_history_only_groups_reserve_the_document_root_without_an_envelope(tmp_path, group):
    """ogy-psjy7: Either history group reserves R against nested publication; both aliases still select R."""
    root = tmp_path / "facts/entries"
    baseline = read_baseline(root, bootstrap=True)
    old: Value = {"kind": "parameter", "id": "duration", "area": "work", "value": 5}
    ref = fingerprint(old)
    transition = event("remove", {"parameter/duration": ref}, {"parameter/duration": None})
    result = save_batch(root, baseline, {"members": []}, events={"retired": transition}, content={ref: old})
    assert result.can_save, result.findings
    assert not base_path(root).exists()
    if group == "content":
        (root / "history/events").rename(tmp_path / "retained-events")
    else:
        (root / "history/content").rename(tmp_path / "retained-content")
    before = contents(root)
    assert load(root.parent).storage_root == root
    assert run(["put", str(root / "notes"), "--file", str(area_batch(tmp_path / "batch.yml", "side"))]) == 3
    assert contents(root) == before and not base_path(root).exists()
    moved = "events" if group == "content" else "content"
    (tmp_path / f"retained-{moved}").rename(root / "history" / moved)
    assert run(["check", str(root)]) == 0


def test_established_parent_evidence_is_not_scanned(tmp_path, monkeypatch):
    """ogy-hn7vi: Once the envelope selects entries, sibling facts cannot block later puts."""
    root = tmp_path / "repo/entries"
    assert run(["put", str(root), "--file", str(area_batch(tmp_path / "side.yml", "side"))]) == 0
    folder = root.parent / "area"
    folder.mkdir()
    (folder / "base.yml").write_text("kind: area\nid: base\narea: base\nsays: Other.\n")
    opening = Path.open

    def reading(path, *args, **kwargs):
        assert path.parent != folder, "established publication read sibling evidence"
        return opening(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", reading)
    assert run(["put", str(root), "--file", str(area_batch(tmp_path / "work.yml", "work"))]) == 0
