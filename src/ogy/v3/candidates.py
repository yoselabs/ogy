"""Parse candidate choices for validation and previews, without establishing effective policy."""

from __future__ import annotations

lazy from collections.abc import Iterator

from ogy.v3.model import Record


def candidate_options(entry: Record) -> list[Record]:
    return entry.records("options")


def decision_body(entry: Record) -> Record:
    return Record({key: value for key, value in entry.data.items() if key != "options"})


def invalid_selections(entry: Record) -> Iterator[tuple[str, str]]:
    for field in ("proposal", "answer"):
        if field in entry.data and not entry.selected(field):
            yield field, entry.child(field).text("chose")
