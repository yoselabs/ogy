from __future__ import annotations

from typing import TYPE_CHECKING

from content_digest import digest

from ogy.entries.model import record_data
from ogy.entries.values import Value, typed_literal

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.entries.model import Record


def fingerprint(value: Value) -> str:
    return digest(typed_literal(value), length=64)


def entry_image(entries: Mapping[str, Record], address: str) -> str | None:
    entry = entries.get(address)
    return fingerprint(record_data(entry)) if entry is not None else None
