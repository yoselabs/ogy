"""Shared identities and integrity requirements for durable event records."""

from __future__ import annotations

from functools import lru_cache

from ogy.entries.model import KINDS, Value, text_matches

HISTORY_DIRECTORY = "history"
HISTORY_GROUPS = frozenset({"events", "content"})


def require(test: object, message: str) -> None:
    if not test:
        raise ValueError(message)


def event_key(value: str) -> bool:
    return text_matches(value, "id")


_HEX = frozenset("0123456789abcdef")


def content_key(value: Value) -> bool:
    return isinstance(value, str) and len(value) == 64 and _HEX.issuperset(value)


@lru_cache(maxsize=65536)
def address_key(value: str) -> bool:
    """Pure in the string, so repeated reference validation costs one lookup."""
    kind, slash, identity = value.partition("/")
    return bool(slash) and kind in KINDS and text_matches(identity, "id")
