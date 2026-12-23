"""Canonical identities shared by transaction and revision collision checks."""

from typing import NoReturn
from unicodedata import normalize
lazy from collections.abc import Iterable

from ogy.entries.model import shape_error


def collision_key(identity: str) -> str:
    """Canonical decomposition after folding covers NFC and NFD filesystems."""
    return normalize("NFD", normalize("NFD", identity).casefold())


def refuse_reuse(identity: str) -> NoReturn:
    shape_error(f"identity {identity} is already used or reserved", "id")


def validate_identity(identity: str, used: Iterable[str], reserved: Iterable[str] = ()) -> None:
    """Refuse base-wide collisions and removed-id reuse with the same normalizer."""
    key = collision_key(identity)
    if any(collision_key(name) == key for names in (used, reserved) for name in names):
        refuse_reuse(identity)
