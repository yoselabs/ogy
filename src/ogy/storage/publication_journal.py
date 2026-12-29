from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.storage.records import file_journal
from ogy.storage.storage_lock import lock_path
from ogy.storage.yaml_format import YAML

if TYPE_CHECKING:
    from pathlib import Path

    from ogy.storage.records.file_journal import UndoRecord


def journal_path(root: Path) -> Path:
    return lock_path(root).with_suffix(".undo")


def encode(record: UndoRecord) -> bytes:
    return file_journal.encode(record, "ogy-publication-undo")


def decode(data: bytes, journal: Path) -> UndoRecord:
    return file_journal.decode(
        data, journal, "ogy-publication-undo", parse=YAML.decode, invalid_journal="invalid or written by an older ogy"
    )


def retain_undo(root: Path, record: UndoRecord) -> None:
    file_journal.retain_undo(journal_path(root), record, "ogy-publication-undo")
