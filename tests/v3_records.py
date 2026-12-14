"""Mutable fixture patches use the typed effects accessor, preserving deletion null."""

from pathlib import Path
from shutil import copy2, copytree
from tempfile import TemporaryDirectory

from ogy.v3.model import Record
from ogy.v3.records import record_data, thaw_value
from ogy.v3.snapshot import Snapshot, base_path, load


def edit_options(entry: Record) -> list[Record]:
    """Build replacement fixture options before applying deliberate invalid test data."""
    data = record_data(entry).get("options", [])
    assert isinstance(data, list)
    entry.write("options", data)
    return [Record(item) for item in data if isinstance(item, dict)]


def patch_record(option: Record) -> Record:
    effects = thaw_value(option.sets())
    assert isinstance(effects, dict)
    option.write("sets", effects)
    return Record(effects)


def load_fixture(root: Path) -> Snapshot:
    """Read a private fixture copy so parallel readers do not contend on shared golden data."""
    with TemporaryDirectory(prefix="ogy-v3-fixture-") as temporary:
        target = Path(temporary) / root.name
        copytree(root, target)
        if root.name == "entries":
            copy2(base_path(root), base_path(target))
        return load(target)
