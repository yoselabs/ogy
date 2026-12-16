"""Publication preserves base identity across direct and entries layouts (ogy-hn7vi)."""

import os
from pathlib import Path
from shutil import copytree

import any_yaml
import pytest
from tests.test_v3_history import event
from tests.test_v3_writer import contents, creates, edit

from ogy.v3 import publication, publication_recovery, storage_lock, writer
from ogy.v3.cli import run
from ogy.v3.inspections import fingerprint
from ogy.v3.publication import publish
from ogy.v3.publication_journal import journal_path
from ogy.v3.snapshot import base_path, load
from ogy.v3.storage import read_baseline
from ogy.v3.storage_lock import lock_home, working_root
from ogy.v3.writer import save_batch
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
        copytree(Path(__file__).parent / "fixtures/v3/pet-shop/entries", root)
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
        assert run(["show", "parameter/duration", str(root)]) == (0 if operation == "edit" else 4)
    assert run(["show", "area/work", str(root)]) == 0


@pytest.mark.parametrize("keep_history", [True, False], ids=["history-and-undo", "undo-only"])
def test_child_refuses_parent_recovery_after_envelope_rollback(tmp_path, monkeypatch, keep_history):
    """ogy-hn7vi: Interrupted rollback leaves the parent reachable after child refusal."""
    root = tmp_path / "facts"
    (root / "parameter").mkdir(parents=True)
    (root / "parameter/duration.yml").write_text("kind: parameter\nid: duration\narea: work\nvalue: 5\n")
    batch = tmp_path / "withdraw.yml"
    any_yaml.replace(batch, withdrawal(load(root)))
    original_publish = writer.publish
    retain = publication_recovery.retain_undo

    def publishing(root, changes, removed, verify, **kwargs):
        def fail():
            message = "injected final verification failure"
            raise ValueError(message)

        return original_publish(root, changes, removed, fail, **kwargs)

    def stop(root, record):
        retain(root, record)
        if base_path(root) not in record.mutable and root / "parameter/duration.yml" in record.mutable:
            raise SystemExit(73)

    with monkeypatch.context() as patch:
        patch.setattr(writer, "publish", publishing)
        patch.setattr(publication_recovery, "retain_undo", stop)
        with pytest.raises(SystemExit, match="73"):
            run(["put", str(root), "--file", str(batch)])
    assert not base_path(root).exists() and not (root / "parameter/duration.yml").exists()
    assert (root / "history/events").is_dir()
    journal = journal_path(root)
    assert journal.exists()
    if not keep_history:
        (root / "history").rename(tmp_path / "retained-history")
    entries = root / "entries"
    before = contents(root)
    evidence = journal.read_bytes()
    journals = {p: p.read_bytes() for p in lock_home().glob("*.undo")}
    assert run(["put", str(entries), "--file", str(area_batch(tmp_path / "create-area.yml", "side"))]) == 3
    assert contents(root) == before and journal.read_bytes() == evidence
    assert {p: p.read_bytes() for p in lock_home().glob("*.undo")} == journals
    assert run(["show", "parameter/duration", str(root)]) == 0
    assert not journal.exists()


@pytest.mark.parametrize("group", ["events", "content"])
def test_history_only_bootstrap_blocks_child_publication(tmp_path, group):
    """ogy-hn7vi: A successful history-only save reserves its unmarked direct parent."""
    root = tmp_path / "facts"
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
    assert run(["put", str(root / "entries"), "--file", str(area_batch(tmp_path / "batch.yml", "side"))]) == 3
    assert contents(root) == before and not base_path(root).exists()
    moved = "events" if group == "content" else "content"
    (tmp_path / f"retained-{moved}").rename(root / "history" / moved)
    assert run(["check", str(root)]) == 0


@pytest.mark.parametrize("sibling", ["product", "parameter"])
def test_parent_shape_scan_has_bounded_io(tmp_path, monkeypatch, sibling):
    """ogy-hn7vi: Adding a deep unrelated tree adds no scans or content reads to put."""
    root = tmp_path / "repo/entries"
    batch = tmp_path / "batch.yml"
    any_yaml.replace(batch, creates())
    assert run(["put", str(root), "--file", str(batch)]) == 0
    scans, opens = [], []
    scandir, opening = os.scandir, Path.open

    def listing(path):
        if not isinstance(path, int):
            scans.append(Path(path))
        return scandir(path)

    def reading(path, *args, **kwargs):
        opens.append(path)
        return opening(path, *args, **kwargs)

    def measure(value):
        any_yaml.replace(batch, edit(load(root), value))
        scans.clear()
        opens.clear()
        with monkeypatch.context() as patch:
            patch.setattr(os, "scandir", listing)
            patch.setattr(Path, "open", reading)
            assert run(["put", str(root), "--file", str(batch)]) == 0
        return len(scans), len(opens)

    small = measure(3)
    unrelated = root.parent / sibling
    for index in range(30):
        folder = unrelated / f"area{index}/term"
        folder.mkdir(parents=True)
        for identity in range(30):
            (folder / f"item{identity}.yml").write_text("unrelated: yaml\n")
    large = measure(4)
    assert not any(path.is_relative_to(unrelated) for path in opens)
    assert not any(path != unrelated and path.is_relative_to(unrelated) for path in scans)
    assert large == small


@pytest.mark.parametrize("shape", ["deep", "invalid-id", "file-link", "kind-link", "history-file", "history-group-link", "dot"])
def test_parent_ignores_shapes_that_are_not_direct_base_documents(tmp_path, shape):
    """ogy-hn7vi: Only regular kind/id files and real history directories reserve a parent."""
    parent = tmp_path / "project"
    parent.mkdir()
    if shape in {"deep", "invalid-id", "file-link"}:
        kind = parent / "parameter"
        kind.mkdir()
        if shape == "deep":
            (kind / "nested").mkdir()
            (kind / "nested/duration.yml").write_text("unrelated: yaml")
        elif shape == "invalid-id":
            (kind / "not.an.id.yml").write_text("unrelated: yaml")
        else:
            (kind / "duration.yml").symlink_to(tmp_path / "missing")
    elif shape == "kind-link":
        (parent / "parameter").symlink_to(tmp_path / "missing", target_is_directory=True)
    elif shape == "history-file":
        (parent / "history").write_text("unrelated")
    elif shape == "history-group-link":
        (parent / "history").mkdir()
        (parent / "history/events").symlink_to(tmp_path / "missing", target_is_directory=True)
    else:
        (parent / ".parameter").mkdir()
        (parent / ".parameter/duration.yml").write_text("unrelated: yaml")
    root = parent / "entries"
    assert run(["put", str(root), "--file", str(area_batch(tmp_path / "batch.yml", "work"))]) == 0
    assert run(["show", "area/work", str(root)]) == 0


@pytest.mark.parametrize("established", [False, True], ids=["first", "established"])
@pytest.mark.parametrize("sibling", ["flow", "history/events", "history/content", "empty-history", "flow/build", "actor/user", "term/en"])
def test_names_alone_do_not_reserve_parent(tmp_path, established, sibling):
    """ogy-hn7vi: First and established entries publications tolerate unrelated names."""
    root = tmp_path / "repo/entries"
    if established:
        assert run(["put", str(root), "--file", str(area_batch(tmp_path / "side.yml", "side"))]) == 0
    if sibling in {"flow", "history/events", "history/content"}:
        assert run(["put", str(root.parent / sibling), "--file", str(area_batch(tmp_path / "sibling.yml", "work"))]) == 0
    elif sibling == "empty-history":
        (root.parent / "history/events").mkdir(parents=True)
    else:
        path = root.parent / f"{sibling}.yml"
        path.parent.mkdir(parents=True)
        path.write_text("project: ordinary config\n")
    assert run(["put", str(root), "--file", str(area_batch(tmp_path / "work.yml", "work"))]) == 0
    assert run(["show", "area/work", str(root)]) == 0


@pytest.mark.parametrize("identity", ["base", "work"])
def test_decoded_parent_entry_still_reserves_parent(tmp_path, identity):
    """ogy-hn7vi: A genuine area/base is evidence even though base is also an envelope name."""
    parent = tmp_path / "repo"
    (parent / "area").mkdir(parents=True)
    (parent / f"area/{identity}.yml").write_text(f"kind: area\nid: {identity}\narea: {identity}\nsays: Work.\n")
    assert run(["put", str(parent / "entries"), "--file", str(area_batch(tmp_path / "batch.yml", "side"))]) == 3


@pytest.mark.parametrize("count", [64, 900])
@pytest.mark.parametrize("relative", ["flow", "history/events", "history/content"])
def test_first_installation_caps_candidate_reads(tmp_path, monkeypatch, count, relative):
    """ogy-hn7vi: Budget exhaustion without genuine evidence allows with at most 64 reads."""
    parent = tmp_path / "repo"
    folder = parent / relative
    folder.mkdir(parents=True)
    for index in range(count):
        (folder / f"item{index}.yml").write_text("project: config\n")
    opening, reads = Path.open, []

    def reading(path, *args, **kwargs):
        if path.parent == folder:
            reads.append(path)
        return opening(path, *args, **kwargs)

    batch = area_batch(tmp_path / "batch.yml", "work")
    monkeypatch.setattr(Path, "open", reading)
    assert run(["put", str(parent / "entries"), "--file", str(batch)]) == 0
    assert len(reads) == 64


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


@pytest.mark.parametrize("candidate", ["unreadable", "mismatch", "directory", "event-config", "content-config", "syntax", "event-link"])
def test_first_installation_ignores_nonrecords(tmp_path, monkeypatch, candidate):
    """ogy-hn7vi: Candidate names require decodable records at the matching path."""
    parent = tmp_path / "repo"
    relative = {
        "event-config": "history/events/test.yml",
        "content-config": "history/content/test.yml",
        "event-link": "history/events/test.yml",
    }
    path = parent / relative.get(candidate, "area/work.yml")
    path.parent.mkdir(parents=True)
    if candidate == "directory":
        path.mkdir()
    elif candidate == "event-link":
        path.symlink_to(tmp_path / "missing")
    else:
        path.write_text(
            "kind: area\nid: other\narea: other\nsays: Other.\n"
            if candidate == "mismatch"
            else "project: ["
            if candidate == "syntax"
            else "project: config\n"
        )
    reading = Path.read_bytes

    def read_bytes(target):
        if target == path and candidate == "unreadable":
            message = "injected unreadable sibling candidate"
            raise PermissionError(message)
        return reading(target)

    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    assert run(["put", str(parent / "entries"), "--file", str(area_batch(tmp_path / "work.yml", "work"))]) == 0


@pytest.mark.parametrize("relative", ["flow", "history/events", "history/content"])
@pytest.mark.parametrize("document", ["build: !!bool invalid\n", "[" * 1200 + "0" + "]" * 1200, "project: ["])
def test_unrelated_decoder_failures_allow_first_publication(tmp_path, relative, document):
    """ogy-hn7vi: Unrelated YAML cannot crash or refuse a first child publication."""
    parent = tmp_path / "repo"
    folder = parent / relative
    folder.mkdir(parents=True)
    (folder / "x.yml").write_text(document)
    batch = area_batch(tmp_path / "batch.yml", "work")
    assert run(["put", str(parent / "entries"), "--file", str(batch)]) == 0
    assert run(["show", "area/work", str(parent / "entries")]) == 0


@pytest.mark.parametrize("failure", [KeyError, RecursionError, TypeError, ValueError, any_yaml.YAMLError, UnicodeError, OSError])
def test_candidate_decoder_boundary_treats_ordinary_failures_as_nonevidence(tmp_path, monkeypatch, failure):
    """ogy-hn7vi: The boundary covers the decoder failure class, not a parser error list."""
    path = tmp_path / "area/work.yml"
    path.parent.mkdir()
    path.write_text("kind: area\nid: work\narea: work\nsays: Work.\n")

    def fail(*args):
        message = "injected candidate decoder failure"
        raise failure(message)

    monkeypatch.setattr(publication, "read_entry", fail)
    assert not publication.parent_document(path, tmp_path)


@pytest.mark.parametrize("failure", [KeyboardInterrupt, SystemExit, MemoryError])
def test_candidate_decoder_preserves_interrupts_and_resource_failure(tmp_path, monkeypatch, failure):
    """ogy-hn7vi: Speculative evidence classification must not suppress process failures."""
    path = tmp_path / "area/work.yml"
    path.parent.mkdir()
    path.write_text("kind: area\nid: work\narea: work\nsays: Work.\n")

    def fail(*args):
        message = "injected process failure"
        raise failure(message)

    monkeypatch.setattr(publication, "read_entry", fail)
    with pytest.raises(failure):
        publication.parent_document(path, tmp_path)


def test_first_candidate_budget_uses_sorted_names(tmp_path, monkeypatch):
    """ogy-hn7vi: Enumeration order cannot change which 64 sibling files are decoded."""
    parent = tmp_path / "repo"
    candidates = []
    for relative in ["history/events", "history/content", "flow", "actor"]:
        folder = parent / relative
        folder.mkdir(parents=True, exist_ok=True)
        for index in reversed(range(20)):
            path = folder / f"item{index:02}.yml"
            path.write_text("project: config\n")
            candidates.append(path)
    children, opening, reads = storage_lock.shape_children, Path.open, []

    def reversed_children(directory):
        return iter(sorted(children(directory), reverse=True))

    def reading(path, *args, **kwargs):
        if path in candidates:
            reads.append(path)
        return opening(path, *args, **kwargs)

    batch = area_batch(tmp_path / "batch.yml", "work")
    monkeypatch.setattr(storage_lock, "shape_children", reversed_children)
    monkeypatch.setattr(Path, "open", reading)
    assert run(["put", str(parent / "entries"), "--file", str(batch)]) == 0
    assert reads == sorted(candidates)[:64]


def test_oversized_candidates_are_not_opened_and_consume_budget(tmp_path, monkeypatch):
    """ogy-0umun: Stat skips large siblings before reading, even if all 64 are oversized."""
    parent = tmp_path / "repo"
    folder = parent / "area"
    folder.mkdir(parents=True)
    for index in range(64):
        with (folder / f"item{index:02}.yml").open("wb") as stream:
            stream.truncate(1024 * 1024 + 1)
    (folder / "work.yml").write_text("kind: area\nid: work\narea: work\nsays: Work.\n")
    opening, reads = Path.open, []

    def reading(path, *args, **kwargs):
        if path.parent == folder:
            reads.append(path)
            message = "injected candidate read refusal"
            raise OSError(message)
        return opening(path, *args, **kwargs)

    batch = area_batch(tmp_path / "batch.yml", "side")
    monkeypatch.setattr(Path, "open", reading)
    assert run(["put", str(parent / "entries"), "--file", str(batch)]) == 0
    assert reads == [], "oversized candidate or file beyond budget was opened"
