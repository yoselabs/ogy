"""Documents of a base: where the bytes are (source), how they decode (format) and what they decoded to before (memo).

Nothing here knows an entry, a lock or Git, so another product with other files can use it (docs/thoughts/shared-storage-layer.md).
A decoding is remembered under a hash of the format's name, its stamp and the very bytes; file times are never looked at. What is
remembered is JSON, and only when it reads back exactly equal, types and key order included, so a remembered value and a decoded one
cannot be told apart."""

from __future__ import annotations

import json
from dataclasses import dataclass
from math import copysign
from typing import TYPE_CHECKING, Protocol

from content_digest import digest, digest_bytes

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping

type Plain = bool | int | float | str | list[Plain] | dict[str, Plain] | None


class FormatError(ValueError):
    """The bytes are not a document of the format. Its text is the parser's own."""


class MemoMismatchError(RuntimeError):
    """A remembered decoding differs from what the same bytes decode to now (only looked for in verify mode)."""


@dataclass(frozen=True)
class Document:
    """One file, decoded. `value` is what the file holds, a mapping in every well-formed file; `body` is for formats that have one."""

    value: Plain
    body: str | None = None


@dataclass(frozen=True)
class Unreadable:
    """A file that did not decode: reported on every run, never remembered."""

    reason: str
    data: bytes
    error: ValueError


@dataclass(frozen=True)
class Stored:
    """One file as the store hands it over. `digest` stands for the file's content: compare it for equality or hand it back."""

    digest: str
    content: Document | Unreadable

    def value(self) -> Plain:
        """What the file holds; raises what decoding it raised."""
        if isinstance(self.content, Unreadable):
            raise self.content.error
        return self.content.value


@dataclass(frozen=True)
class View:
    """A base as one read found it. `id` stands for every name and content in it: the same id, the same content."""

    id: str
    documents: Mapping[str, Stored]


class Format(Protocol):
    name: str
    suffix: str

    @property
    def stamp(self) -> str:
        """Changes whenever `decode` could return something else for some bytes."""
        ...

    def decode(self, data: bytes) -> Document:
        """Raises `FormatError`, or another `ValueError` for bytes that are no text."""
        ...


class Source(Protocol):
    def files(self, at: str | None = None) -> Mapping[str, bytes]:
        """Name below the base, with `/` between its parts, to the file's bytes: as they are now, or as the commit `at` holds them.
        A `ValueError` that names the base when it has no such old state."""
        ...


class Memo(Protocol):
    def get_many(self, keys: Collection[str]) -> Mapping[str, bytes]: ...

    def put_many(self, items: Mapping[str, bytes]) -> None: ...


class NoMemo:
    """Remembers nothing: every file is decoded."""

    def get_many(self, keys: Collection[str]) -> Mapping[str, bytes]:  # noqa: ARG002 - the Memo's signature
        return {}

    def put_many(self, items: Mapping[str, bytes]) -> None:
        pass


@dataclass(frozen=True)
class Read:
    """Files a caller has already read, so that it can look at their bytes before anything is decoded."""

    contents: Mapping[str, bytes]

    def files(self, at: str | None = None) -> Mapping[str, bytes]:
        if at is not None:
            message = f"files already read have no old state {at}"
            raise ValueError(message)
        return self.contents


class DocumentStore:
    def __init__(self, source: Source, format: Format, memo: Memo, *, verify: bool = False) -> None:  # noqa: A002 - the design's word
        self.source, self.format, self.memo, self.verify = source, format, memo, verify

    def read(self, at: str | None = None) -> View:
        """Every file of the source with the format's suffix, in the source's order."""
        files = {name: data for name, data in self.source.files(at).items() if name.endswith(self.format.suffix)}
        head = f"{self.format.name}\0{self.format.stamp}\0".encode()
        keys = {name: digest_bytes(head + data, length=64) for name, data in files.items()}
        known = self.memo.get_many(set(keys.values()))
        fresh: dict[str, bytes] = {}
        result: dict[str, Stored] = {}
        for name, data in files.items():
            key = keys[name]
            content = recalled(known[key]) if key in known else None
            if content is None:
                content = self.decoded(data)
                if isinstance(content, Document) and (text := remembered(content)) is not None:
                    fresh[key] = text
            elif self.verify:
                self.compare(name, content, self.decoded(data))
            result[name] = Stored(digest_bytes(data, length=64), content)
        self.memo.put_many(fresh)
        return View(digest(sorted([name, stored.digest] for name, stored in result.items()), length=64), result)

    def compare(self, name: str, recalled: Document, now: Document | Unreadable) -> None:
        if isinstance(now, Document) and now.body == recalled.body and identical(now.value, recalled.value):
            return
        message = f"the cache holds another decoding of {name}; delete the cache and report this"
        raise MemoMismatchError(message)

    def decoded(self, data: bytes) -> Document | Unreadable:
        try:
            return self.format.decode(data)
        except ValueError as error:
            return Unreadable(str(error), data, error)


def remembered(document: Document) -> bytes | None:
    """The document as the memo keeps it; None when that would not read back as the very same document."""
    try:
        if shares_a_container(document.value, set()):
            return None
        text = json.dumps([document.value, document.body], ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
    except TypeError, ValueError, RecursionError:
        return None
    found = recalled(text)
    return text if found is not None and found.body == document.body and identical(found.value, document.value) else None


def recalled(text: bytes) -> Document | None:
    try:
        value, body = json.loads(text)
    except TypeError, ValueError, RecursionError:
        return None
    return Document(value, body)


def shares_a_container(value: object, seen: set[int]) -> bool:
    """One list or mapping in two places would come back as two."""
    if not isinstance(value, (dict, list)):
        return False
    if id(value) in seen:
        return True
    seen.add(id(value))
    return any(shares_a_container(item, seen) for item in (value.values() if isinstance(value, dict) else value))


def identical(one: object, other: object) -> bool:
    """Equal with types, key order and the sign of zero: `==` alone takes True, 1 and 1.0 for one value."""
    if type(one) is not type(other):
        return False
    if isinstance(one, dict) and isinstance(other, dict):
        return list(one) == list(other) and all(identical(item, other[key]) for key, item in one.items())
    if isinstance(one, list) and isinstance(other, list):
        return len(one) == len(other) and all(map(identical, one, other, strict=True))
    if isinstance(one, float) and isinstance(other, float):
        return one == other and copysign(1.0, one) == copysign(1.0, other)
    return one == other
