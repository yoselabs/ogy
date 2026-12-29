from contextlib import nullcontext
lazy from collections.abc import Callable
lazy from pathlib import Path

import pytest

from ogy.storage.records.file_store import FilesStore
from ogy.storage.records.memory_store import MemoryStore
from ogy.storage.records.store_settings import FileSettings
from ogy.storage.yaml_format import YAML
lazy from ogy.storage.document_store import Store


@pytest.fixture(params=["memory", "files"])
def store_factory(request: pytest.FixtureRequest, tmp_path: Path) -> Callable[[], Store]:
    def create() -> Store:
        if request.param == "memory":
            return MemoryStore(YAML, create_only=lambda name: name.startswith("history/"))
        return FilesStore(
            tmp_path / "base",
            FileSettings(
                format=YAML,
                journal=tmp_path / "undo",
                envelope="contract-undo",
                guard=nullcontext,
                create_only=lambda name: name.startswith("history/"),
                retain=lambda path: False,
                prefix=".owned-",
            ),
        )

    return create
