"""Canonical typed meaning shared by inspection and durable content references."""

from __future__ import annotations

from content_digest import digest

from ogy.v3.values import Value, typed_literal


def fingerprint(value: Value) -> str:
    """Canonical typed meaning, including unresolved markers distinct from literal text."""
    return digest(typed_literal(value), length=64)
