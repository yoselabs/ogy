"""Shared identities and integrity requirements for durable event records."""

from __future__ import annotations

from ogy.v3.model import KINDS, Value, text_matches


def require(test: object, message: str) -> None:
    if not test:
        raise ValueError(message)


def event_key(value: str) -> bool:
    return text_matches(value, "id")


def content_key(value: Value) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def address_key(value: str) -> bool:
    kind, slash, identity = value.partition("/")
    return bool(slash) and kind in KINDS and text_matches(identity, "id")
