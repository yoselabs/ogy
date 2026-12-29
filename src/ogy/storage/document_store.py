from __future__ import annotations

import json
from dataclasses import dataclass
from math import copysign
from typing import TYPE_CHECKING, Protocol

from content_digest import digest, digest_bytes

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Mapping, Sequence

type Plain = bool | int | float | str | list[Plain] | dict[str, Plain] | None


class FormatError(ValueError):
    pass


class MemoMismatchError(RuntimeError):
    pass


class CreateOnlyError(ValueError):
    pass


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
    def stamp(self) -> str: ...

    def decode(self, data: bytes) -> Document: ...

    def encode(self, name: str, document: Document, /) -> bytes: ...


@dataclass(frozen=True)
class Put:
    id: str
    document: Document


@dataclass(frozen=True)
class Delete:
    id: str


class StaleError(ValueError):
    def __init__(self, ids: Collection[str]) -> None:
        self.ids = frozenset(ids)
        super().__init__(f"stale records: {', '.join(sorted(ids))}")


class Store(Protocol):
    def get(self, ids: Collection[str] | None = None) -> Mapping[str, Stored]: ...

    def save(
        self, changes: Sequence[Put | Delete], *, seen: Mapping[str, str | None], accept: Callable[[], None] | None = None
    ) -> Mapping[str, str]: ...


class Source(Protocol):
    def files(self, at: str | None = None) -> Mapping[str, bytes]: ...


class Memo(Protocol):
    def get_many(self, keys: Collection[str]) -> Mapping[str, bytes]: ...

    def put_many(self, items: Mapping[str, bytes]) -> None: ...


class NoMemo:
    def get_many(self, keys: Collection[str]) -> Mapping[str, bytes]:  # noqa: ARG002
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
    def __init__(self, source: Source, format: Format, memo: Memo, *, verify: bool = False) -> None:  # noqa: A002
        self.source, self.format, self.memo, self.verify = source, format, memo, verify

    def read(self, at: str | None = None) -> View:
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
        return View(digest(sorted([ascii(name), stored.digest] for name, stored in result.items()), length=64), result)

    def compare(self, name: str, recalled: Document, now: Document | Unreadable) -> None:
        if isinstance(now, Document) and now.body == recalled.body and identical(now.value, recalled.value):
            return
        raise MemoMismatchError(name)

    def decoded(self, data: bytes) -> Document | Unreadable:
        try:
            return self.format.decode(data)
        except ValueError as error:
            return Unreadable(str(error), data, error)


def remembered(document: Document) -> bytes | None:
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
    if not isinstance(value, (dict, list)):
        return False
    if id(value) in seen:
        return True
    seen.add(id(value))
    return any(shares_a_container(item, seen) for item in (value.values() if isinstance(value, dict) else value))


def identical(one: object, other: object) -> bool:
    if type(one) is not type(other):
        return False
    if isinstance(one, dict) and isinstance(other, dict):
        return list(one) == list(other) and all(identical(item, other[key]) for key, item in one.items())
    if isinstance(one, list) and isinstance(other, list):
        return len(one) == len(other) and all(map(identical, one, other, strict=True))
    if isinstance(one, float) and isinstance(other, float):
        return one == other and copysign(1.0, one) == copysign(1.0, other)
    return one == other
