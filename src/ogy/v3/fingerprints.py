"""Canonical typed meaning shared by inspection and durable content references."""

from __future__ import annotations

from content_digest import digest

from ogy.v3.values import Value, typed_literal


def fingerprint(value: Value) -> str:
    """Canonical typed meaning, including unresolved markers distinct from literal text."""
    if isinstance(value, dict) and value.get("kind") == "decision" and isinstance(value.get("effective"), list):
        # Prescription traversal order is evidence history, not decision meaning.
        effective = value["effective"]
        if isinstance(effective, list):
            value = {**value, "effective": sorted(effective, key=fingerprint)}
    return digest(typed_literal(value), length=64)
