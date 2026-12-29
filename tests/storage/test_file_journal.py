from pathlib import Path

from content_digest import digest_bytes

from ogy.storage import publication_journal as journal
from ogy.storage.publication_recovery import recover_publication
from ogy.storage.records.file_journal import UndoImage, UndoRecord


def test_current_journal_bytes_are_frozen() -> None:
    path = Path("/base/entries/history/events/x.yml")
    record = UndoRecord(
        {Path("/base/base.yml"): UndoImage((b"old\n", 0o640), "a" * 64)},
        {Path("/base/entries")},
        {path},
        {path: (3, 5)},
        {path.parent / ".ogy-v3-owned-x"},
    )
    assert journal.encode(record) == (
        b"- ogy-publication-undo\n- 1\n- mutable:\n    /base/base.yml:\n      before:\n"
        b"        bytes: 6f6c640a\n        mode: 416\n"
        b"      after: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n"
        b"  missing:\n  - /base/entries\n  planned:\n  - /base/entries/history/events/x.yml\n"
        b"  witnesses:\n    /base/entries/history/events/x.yml:\n      dev: 3\n      ino: 5\n"
        b"  directories:\n  - /base/entries/history/events/.ogy-v3-owned-x\n"
    )


def test_old_journal_recovers_exact_bytes_and_mode(tmp_path: Path) -> None:
    root = tmp_path / "entries"
    root.mkdir()
    target = tmp_path / "base.yml"
    target.write_bytes(b"after\n")
    pending = journal.journal_path(root)
    pending.parent.mkdir(parents=True, exist_ok=True)
    pending.write_bytes(
        (
            "- ogy-publication-undo\n- 1\n- mutable:\n"
            f"    {target}:\n      before:\n        bytes: 6f6c640a\n        mode: 416\n"
            f"      after: {digest_bytes(b'after\n', length=64)}\n"
            "  missing: []\n  planned: []\n  witnesses: {}\n  directories: []\n"
        ).encode()
    )
    assert recover_publication(root) == ()
    assert target.read_bytes() == b"old\n"
    assert target.stat().st_mode & 0o7777 == 0o640
    assert not pending.exists()
