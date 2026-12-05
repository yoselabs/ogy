"""The receipt of a proof item: the hash of the test or place it names, kept in the `proofs` of a built line, so a test that was
edited, renamed or removed is seen beside the entry that names it (change-detection-design 3.2).

A place (`code:<path>#<symbol>`) is hashed as the symbol. A test id (`<path>::<function>`, `<path>::<Class>::<function>`) is hashed
as the symbol in a Python file, else as the whole file (a test of another language is witnessed by its report, not by a
symbol). Plain data in, plain data out."""

from typing import TYPE_CHECKING

from content_digest import digest_text

from ogy import evidence

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.declared import Scheme

UNREAD = "unread"  # the receipt of a proof item whose file cannot be read


def receipt(item: str, read: evidence.Read, schemes: Mapping[str, Scheme]) -> str:
    """The hash of the test or place a proof item names now; `UNREAD` when its file or symbol is not there."""
    if evidence.is_place(item, schemes):
        return evidence.receipt(item, read, schemes) or UNREAD
    path, sep, name = item.partition("::")
    text = read(path)
    if text is None:
        return UNREAD
    found = evidence.symbol_hash(text, name.replace("::", "."), "python") if sep and path.endswith(".py") else None
    return found or digest_text(text, length=evidence.HASH_LENGTH)
