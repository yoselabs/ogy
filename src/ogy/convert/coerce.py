"""Narrow a v1 value to the shape a mapper expects. Input v1's own check rejects never gets here; nothing is repaired."""

from __future__ import annotations

from typing import cast

lazy from ogy.v3.values import Value


def mapping(raw: Value) -> dict[str, Value]:
    return raw if isinstance(raw, dict) else {}


def sequence(raw: Value) -> list[Value]:
    return raw if isinstance(raw, list) else []


def words(raw: Value) -> list[str]:
    """Every item of a list (or the one text) as text."""
    return [str(item) for item in ([raw] if isinstance(raw, str) else sequence(raw))]


def value(raw: object) -> Value:
    """A list or mapping built from typed parts, seen as a v3 value (containers are invariant in the checker's eyes)."""
    return cast("Value", raw)
