"""Strict versioned publication evidence and its durable lifetime."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
lazy from typing import Never

import any_yaml
from atomic_io import atomic_write_bytes, fsync_directory

from ogy.storage.storage_lock import lock_path
from ogy.storage.yaml_format import YAML
lazy from ogy.entries.model import Value


class ReloadRefusedError(ValueError):
    """The real reader could not reconstruct the validated candidate."""


@dataclass(frozen=True)
class UndoImage:
    before: tuple[bytes, int] | None
    after: str | None


@dataclass
class UndoRecord:
    mutable: dict[Path, UndoImage]
    missing: set[Path]
    planned: set[Path]
    witnesses: dict[Path, tuple[int, int]]
    directories: set[Path]

    def paths(self) -> set[Path]:
        return set(self.mutable) | self.missing | self.planned | set(self.witnesses) | self.directories


def journal_path(root: Path) -> Path:
    return lock_path(root).with_suffix(".undo")


def encode(record: UndoRecord) -> bytes:
    body: Value = {
        "mutable": {
            str(path): {
                "before": None if image.before is None else {"bytes": image.before[0].hex(), "mode": image.before[1]},
                "after": image.after,
            }
            for path, image in sorted(record.mutable.items())
        },
        "missing": [str(path) for path in sorted(record.missing)],
        "planned": [str(path) for path in sorted(record.planned)],
        "witnesses": {str(path): {"dev": dev, "ino": ino} for path, (dev, ino) in sorted(record.witnesses.items())},
        "directories": [str(path) for path in sorted(record.directories)],
    }
    # A sequence makes old readers refuse before their permissive child("before") lookup.
    return any_yaml.dump(["ogy-publication-undo", 1, body]).encode("utf-8")


def invalid(message: str) -> Never:
    raise ValueError(message)


def mapping(value: object, keys: set[str] | None = None) -> dict[str, object]:
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value) or (keys is not None and value.keys() != keys):
        invalid("invalid mapping fields")
    return dict(value)


def path_value(value: object) -> Path:
    if not isinstance(value, str) or not value or not Path(value).is_absolute() or ".." in Path(value).parts:
        invalid("invalid absolute path")
    return Path(value)


def path_set(value: object) -> set[Path]:
    if not isinstance(value, list):
        invalid("invalid path list")
    paths = {path_value(item) for item in value}
    if len(paths) != len(value):
        invalid("duplicate path")
    return paths


def integer(value: object, *, maximum: int | None = None) -> int:
    if type(value) is not int or value < 0 or (maximum is not None and value > maximum):
        invalid("invalid integer")
    return value


def image_value(value: object) -> UndoImage:
    item = mapping(value, {"before", "after"})
    before = None
    if item["before"] is not None:
        saved = mapping(item["before"], {"bytes", "mode"})
        raw = saved["bytes"]
        if not isinstance(raw, str) or re.fullmatch(r"(?:[0-9a-f]{2})*", raw) is None:
            invalid("invalid before bytes")
        before = bytes.fromhex(raw), integer(saved["mode"], maximum=0o7777)
    after = item["after"]
    if after is not None and (not isinstance(after, str) or re.fullmatch(r"[0-9a-f]{64}", after) is None):
        invalid("invalid after digest")
    if before is None and after is None:
        invalid("absent before and after")
    return UndoImage(before, after)


def decode_record(raw: object) -> UndoRecord:
    if not isinstance(raw, list) or len(raw) != 3 or raw[0] != "ogy-publication-undo" or type(raw[1]) is not int or raw[1] != 1:
        invalid("unsupported envelope or version")
    body = mapping(raw[2], {"mutable", "missing", "planned", "witnesses", "directories"})
    mutable = {path_value(name): image_value(value) for name, value in mapping(body["mutable"]).items()}
    witnesses = {}
    for name, value in mapping(body["witnesses"]).items():
        witness = mapping(value, {"dev", "ino"})
        witnesses[path_value(name)] = integer(witness["dev"]), integer(witness["ino"])
    record = UndoRecord(mutable, path_set(body["missing"]), path_set(body["planned"]), witnesses, path_set(body["directories"]))
    if not witnesses.keys() <= record.planned or record.planned & mutable.keys():
        invalid("inconsistent destinations")
    return record


def decode(data: bytes, journal: Path) -> UndoRecord:
    try:
        record = decode_record(YAML.decode(data).value)
    except (ValueError, TypeError) as error:
        message = f"publication journal {journal} is invalid or written by an older ogy: {error}"
        raise ReloadRefusedError(message) from error
    else:
        return record


def retain_undo(root: Path, record: UndoRecord) -> None:
    atomic_write_bytes(journal_path(root), encode(record))


def forget_undo(journal: Path) -> None:
    journal.unlink()
    fsync_directory(journal.parent)
