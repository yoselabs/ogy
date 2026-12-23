"""Canonical typed meaning shared by inspection and durable content references."""

from __future__ import annotations

from typing import TYPE_CHECKING

from content_digest import digest

from ogy.entries.model import record_data
from ogy.entries.values import Value, typed_literal

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.entries.model import Record


def fingerprint(value: Value) -> str:
    """Canonical typed meaning, including unresolved markers distinct from literal text."""
    return digest(typed_literal(value), length=64)


def entry_image(entries: Mapping[str, Record], address: str) -> str | None:
    """The content reference of one entry as it stands, or `None` when it is absent: what an event's before and after record."""
    entry = entries.get(address)
    return fingerprint(record_data(entry)) if entry is not None else None
