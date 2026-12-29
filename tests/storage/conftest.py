from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from any_document_store import Delete, FilesStore, Put, StaleError

from ogy.storage.publication_recovery import settings_for

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Mapping, Sequence
    from pathlib import Path

    from any_document_store import Store, Stored


class EntryStore:
    def __init__(self, store: FilesStore) -> None:
        self.store = store

    def get(self, ids: Collection[str] | None = None) -> Mapping[str, Stored]:
        selected = None if ids is None else {entry_id(name) for name in ids}
        return {contract_id(name): value for name, value in self.store.get(selected).items()}

    def save(
        self, changes: Sequence[Put | Delete], *, seen: Mapping[str, str | None], accept: Callable[[], None] | None = None
    ) -> Mapping[str, str]:
        records = [Put(entry_id(item.id), item.document) if isinstance(item, Put) else Delete(entry_id(item.id)) for item in changes]
        try:
            saved = self.store.save(records, seen={entry_id(name): value for name, value in seen.items()}, accept=accept)
        except StaleError as error:
            raise StaleError({contract_id(name) for name in error.ids}) from error
        return {contract_id(name): value for name, value in saved.items()}


def entry_id(name: str) -> str:
    return "entries/" + "/".join(
        part if index == 0 and part == "history" else f"record-{part}" for index, part in enumerate(name.split("/"))
    )


def contract_id(name: str) -> str:
    return "/".join(part.removeprefix("record-") for part in name.removeprefix("entries/").split("/"))


@pytest.fixture
def store_factory(tmp_path: Path) -> Callable[[], Store]:
    def create() -> Store:
        base = tmp_path / "base"
        return EntryStore(FilesStore(base, settings_for(base / "entries")))

    return create
