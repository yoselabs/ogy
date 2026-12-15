"""Read a loosely typed v1 value as the shape a mapper expects, so a malformed value reads as empty instead of failing."""

from __future__ import annotations

from typing import cast

from ogy.convert.track import decline
lazy from ogy.v3.values import Value


def mapping(raw: Value) -> dict[str, Value]:
    if not isinstance(raw, dict) and raw not in (None, "", [], {}):
        decline(raw)
    return raw if isinstance(raw, dict) else {}


def sequence(raw: Value) -> list[Value]:
    if not isinstance(raw, list) and raw not in (None, "", [], {}):
        decline(raw)
    return raw if isinstance(raw, list) else []


def words(raw: Value) -> list[str]:
    """Every item of a list (or the one text) as text."""
    return [str(item) for item in ([raw] if isinstance(raw, str) else sequence(raw))]


def value(raw: object) -> Value:
    """A list or mapping built from typed parts, seen as a v3 value (containers are invariant in the checker's eyes)."""
    return cast("Value", raw)
