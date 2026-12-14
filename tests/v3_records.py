"""Typed fixture patches and immutable Git replies for v3 scenarios."""

from typing import TYPE_CHECKING

from git_porcelain import blob_sha
from git_porcelain.real import Done

from ogy.v3.model import Record
from ogy.v3.records import record_data, thaw_value

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence


def snapshot_reply(files: Mapping[str, bytes], args: Sequence[str], stdin: str | None) -> Done:
    if args[0] == "ls-tree":
        listing = "".join(f"100644 blob {blob_sha(content)}\t{path}\0" for path, content in files.items())
        return Done(0, listing.encode(), "")
    assert tuple(args) == ("cat-file", "--batch") and stdin is not None
    objects = {str(blob_sha(content)): content for content in files.values()}
    raw = b"".join(f"{oid} blob {len(objects[oid])}\n".encode() + objects[oid] + b"\n" for oid in stdin.splitlines())
    return Done(0, raw, "")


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
