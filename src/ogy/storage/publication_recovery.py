from __future__ import annotations

from contextlib import nullcontext
from typing import TYPE_CHECKING, cast
lazy from pathlib import Path

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import record_data, validate_entry
from ogy.storage.documents import document_bytes
from ogy.storage.path_inspection import InspectionError
from ogy.storage.publication_journal import journal_path
from ogy.storage.records import publication_recovery as file_recovery
from ogy.storage.records.file_journal import ReloadRefusedError
from ogy.storage.records.file_paths import validate_destinations as validate_paths
from ogy.storage.records.publication_recovery import (
    before_image,
    listing,
    read_bytes,
)
from ogy.storage.records.store_settings import FileSettings
from ogy.storage.sources import WorktreeSource
from ogy.storage.storage_lock import base_path, working_root
from ogy.storage.yaml_format import YAML
lazy from ogy.storage.document_store import Document

if TYPE_CHECKING:
    from ogy.entries.model import Value


class PublicationFormat:
    name = YAML.name
    suffix = YAML.suffix
    stamp = YAML.stamp

    def decode(self, data: bytes) -> Document:
        return YAML.decode(data)

    def encode(self, name: str, document: Document) -> bytes:
        if document.body is not None:
            message = "YAML documents cannot have a body"
            raise ValueError(message)
        return document_bytes(Path(name + self.suffix), document.value)


def settings_for(root: Path) -> FileSettings:
    return FileSettings(
        format=PublicationFormat(),
        journal=journal_path(root),
        envelope="ogy-publication-undo",
        guard=nullcontext,
        create_only=lambda name: name.startswith("entries/history/"),
        retain=lambda path: retained_content(root, path),
        prefix=".ogy-v3-owned-",
        directories=("entries",),
        validate=lambda paths: validate_destinations(root, paths),
        files=lambda: WorktreeSource(root, bootstrap=True).files(),
        retention_order=lambda path: (path.parent.name == "content", str(path)),
        invalid_journal="invalid or written by an older ogy",
    )


def validate_destinations(root: Path, paths: set[Path]) -> None:
    root = working_root(root)
    base = base_path(root).parent
    for path in sorted(paths):
        if not (path.is_relative_to(root) or path in {base, base_path(root)}):
            message = f"destination outside canonical base: {path}"
            raise ReloadRefusedError(message)
    try:
        validate_paths(base, paths)
    except ValueError as error:
        raise ReloadRefusedError(str(error)) from error


def retained_content(root: Path, path: Path) -> bool:
    if path.parent != root / "history/content":
        return False
    for event in sorted(listing(root / "history/events") or ()):
        if event.suffix != ".yml":
            continue
        value = YAML.decode(read_bytes(event)).value
        if not isinstance(value, dict):
            message = f"cannot inspect surviving history event: {event}"
            raise ReloadRefusedError(message)
        for side in ("before", "after"):
            references = value.get(side)
            if isinstance(references, dict):
                for address, ref in references.items():
                    if ref == path.stem and not live_reference(root, address, path.stem):
                        return True
    return False


def live_reference(root: Path, address: str, ref: str) -> bool:
    path = root / f"{address}.yml"
    validate_destinations(root, {path})
    live = before_image(path, required=False)
    if live is None:
        return False
    try:
        entry = validate_entry(cast("Value", YAML.decode(live[0]).value))
    except ValueError:
        return False
    else:
        return fingerprint(record_data(entry)) == ref


def recover_publication(root: Path) -> tuple[str, ...]:
    try:
        root = working_root(root)
        return file_recovery.recover_publication(root.parent, settings_for(root))
    except (OSError, InspectionError) as error:
        message = f"publication recovery unavailable for {root}: {error}"
        raise ReloadRefusedError(message) from error
