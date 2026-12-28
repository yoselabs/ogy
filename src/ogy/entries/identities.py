from typing import NoReturn
from unicodedata import normalize
lazy from collections.abc import Iterable

from ogy.entries.model import shape_error


def collision_key(identity: str) -> str:
    return normalize("NFD", normalize("NFD", identity).casefold())


def refuse_reuse(identity: str) -> NoReturn:
    shape_error(f"identity {identity} is already used or reserved", "id")


def validate_identity(identity: str, used: Iterable[str], reserved: Iterable[str] = ()) -> None:
    key = collision_key(identity)
    if any(collision_key(name) == key for names in (used, reserved) for name in names):
        refuse_reuse(identity)
