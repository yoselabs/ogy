"""A command reads the base from disk once per process (decision/one-load-per-process; the slow reads are bead ogy-gdoa6)."""

import json
from pathlib import Path
from shutil import copytree

import pytest

from ogy.adapters import cli_answer
from ogy.adapters.cli import run
from ogy.review.review_cards import review_cards
from ogy.storage import snapshot as snapshot_module
from ogy.storage.snapshot import load
from ogy.write import writer as writer_module

POND = Path(__file__).parents[2] / "tests/fixtures/v3/pet-shop/entries"
POLICY = "decision/hold-policy"
# Commands that read the base more than once today; ogy-gdoa6 is the speed fix, and the xfail turns into a failure when it lands.
RELOADS = {
    "answer": "answer reads the base 5 times: every read after the first is compared or proves a save (ogy-gdoa6)",
    "put": "put reads the base 4 times today (ogy-gdoa6)",
}


def arguments(command: str, root: Path, tmp_path: Path) -> list[str]:
    if command == "show":
        return ["show", POLICY, str(root)]
    if command == "check":
        return ["check", str(root)]
    if command == "answer":
        seen = review_cards(load(root), [POLICY]).fingerprint
        return ["answer", str(root), POLICY, "long", "--seen", seen, "--said", "Hold five days.", "--by", "owner"]
    batch = tmp_path / "batch.json"
    members = [{"address": "term/leash", "create": {"area": "shop", "says": "A leash.", "avoid": ["lead"]}}]
    batch.write_text(json.dumps({"members": members, "inspection": {"absent": ["term/leash"]}}))
    return ["put", str(root), "--file", str(batch)]


@pytest.mark.parametrize(
    "command",
    [
        "show",
        "check",
        pytest.param("answer", marks=pytest.mark.xfail(reason=RELOADS["answer"], strict=True)),
        pytest.param("put", marks=pytest.mark.xfail(reason=RELOADS["put"], strict=True)),
    ],
)
def test_command_reads_the_base_once(command, tmp_path, monkeypatch, capsys):
    """Given a synthetic base, each command reads the files of the base once, however many snapshots it builds."""
    root = copytree(POND, tmp_path / "shop" / "entries")
    argv = arguments(command, root, tmp_path)
    capsys.readouterr()
    reads: list[int] = []
    original = snapshot_module.snapshot_files

    def counted(*args, **kwargs):
        reads.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(snapshot_module, "snapshot_files", counted)
    assert run(argv) == 0, argv
    assert len(reads) == 1, reads


@pytest.mark.parametrize("command", ["answer", "put"])
def test_write_parses_only_what_it_has_not_parsed(command, tmp_path, monkeypatch, capsys):
    """Given unchanged files, a write parses them once before saving and once as staged; the saved copy is compared (ogy-gdoa6)."""
    root = copytree(POND, tmp_path / "shop" / "entries")
    argv = arguments(command, root, tmp_path)
    capsys.readouterr()
    parsed: list[Path] = []
    original = snapshot_module.decode_history

    def counted(files, base):
        parsed.append(base)
        return original(files, base)

    monkeypatch.setattr(snapshot_module, "decode_history", counted)
    assert run(argv) == 0, argv
    assert len(parsed) == 2, parsed
    assert parsed[0] == root != parsed[1]


def test_answer_reads_again_what_changed_before_the_lock(tmp_path, monkeypatch, capsys):
    """Given an entry edited after the answer's first load, the answer is judged against the edited file."""
    root = copytree(POND, tmp_path / "shop" / "entries")
    argv = arguments("answer", root, tmp_path)
    capsys.readouterr()
    decision = root / "decision" / "hold-policy.yml"
    original = cli_answer.answered_on_main

    def edited(snapshot, records):
        decision.write_text(decision.read_text().replace("says: ", "says: Now. "))
        return original(snapshot, records)

    monkeypatch.setattr(cli_answer, "answered_on_main", edited)
    assert run(argv) == 3
    assert "review changed" in capsys.readouterr().err


@pytest.mark.parametrize("command", ["answer", "put"])
def test_what_a_write_reuses_equals_a_fresh_parse(command, tmp_path, monkeypatch, capsys):
    """Given a write that reuses a parse, every part of that snapshot equals what parsing the files then gives (ogy-gdoa6)."""
    root = copytree(POND, tmp_path / "shop" / "entries")
    argv = arguments(command, root, tmp_path)
    reuse, reused = snapshot_module.reuse, []

    def checked(snapshot, known, files, base):
        if not reuse(snapshot, known, files, base):
            return False
        fresh = snapshot_module.load_locked(snapshot.storage_root, repository=snapshot.repository, bootstrap=True, recover=False)
        for name in ("entries", "subjects", "errors", "context", "history", "forks", "reserved_ids", "reserved_parts", "observed_files"):
            assert getattr(snapshot, name) == getattr(fresh, name), name
        reused.append(snapshot)
        return True

    monkeypatch.setattr(snapshot_module, "reuse", checked)
    assert run(argv) == 0, argv
    assert len(reused) >= 2
    assert reused[-1].storage_root == root


def saved_bytes(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in sorted(root.rglob("*.yml"))}


def alter_written(root: Path) -> None:
    path = root / "term" / "leash.yml"
    path.write_text(path.read_text().replace("A leash.", "A lead."))


def alter_untouched(root: Path) -> None:
    path = root / "decision" / "hold-policy.yml"
    path.write_text(path.read_text().replace("says: ", "says: Now. "))


def add_file(root: Path) -> None:
    (root / "term" / "collar.yml").write_text("kind: term\nid: collar\narea: shop\nsays: A collar.\navoid: [band]\n")


def remove_untouched(root: Path) -> None:
    (root / "decision" / "hold-policy.yml").unlink()


def break_written(root: Path) -> None:
    (root / "term" / "leash.yml").write_text("kind: [")


@pytest.mark.parametrize("damage", [alter_written, alter_untouched, add_file, remove_untouched, break_written])
def test_a_file_changed_after_publication_is_still_caught(damage, tmp_path, monkeypatch, capsys):
    """Given a saved file that is not what staging proved, the write is refused and the base is put back (ogy-gdoa6)."""
    root = copytree(POND, tmp_path / "shop" / "entries")
    argv = arguments("put", root, tmp_path)
    capsys.readouterr()
    before = saved_bytes(root)
    publish = writer_module.publish

    def damaged(at, changes, removed, verify, **kwargs):
        def late():
            damage(at)
            return verify()

        return publish(at, changes, removed, late, **kwargs)

    monkeypatch.setattr(writer_module, "publish", damaged)
    assert run(argv) == 3, capsys.readouterr()
    after = saved_bytes(root)
    # The write is undone, except where the file it wrote was changed by someone else: that edit is kept.
    assert ("term/leash.yml" in after) == (damage in {alter_written, break_written}), after.keys()
    assert damage is not alter_written or b"A lead." in after["term/leash.yml"]
    if damage in {alter_written, break_written}:
        assert {**after, "term/leash.yml": b""} == {**before, "term/leash.yml": b""}


def added_event(root: Path) -> Path:
    return next((root / "history").rglob("*.yml"))


def base_file(root: Path) -> Path:
    return root.parent / "base.yml"


@pytest.mark.parametrize("find", [added_event, base_file])
def test_history_or_base_changed_after_publication_is_still_caught(find, tmp_path, monkeypatch, capsys):
    """Given an event or base.yml that is not what staging proved, the answer is refused (ogy-gdoa6)."""
    root = copytree(POND, tmp_path / "shop" / "entries")
    base_file(root).write_text("format: ogy-v3\nconstitution: area/shop\n")
    argv = arguments("answer", root, tmp_path)
    capsys.readouterr()
    decision = (root / f"{POLICY}.yml").read_bytes()
    publish = writer_module.publish

    def damaged(at, changes, removed, verify, **kwargs):
        def late():
            path = find(root)
            path.write_text(path.read_text() + "extra: 1\n")
            return verify()

        return publish(at, changes, removed, late, **kwargs)

    monkeypatch.setattr(writer_module, "publish", damaged)
    assert run(argv) == 3, capsys.readouterr()
    assert (root / f"{POLICY}.yml").read_bytes() == decision
