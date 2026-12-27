"""The shared lifetime of trusted indexes and pure record work during one check."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol, cast

if TYPE_CHECKING:
    from collections.abc import Callable, Generator


@dataclass
class Trust:
    """Indexes match their entries and record-local results may be reused until the check ends."""

    valid: bool = True
    memo: dict[tuple[int, tuple[object, ...]], tuple[object, object]] = field(default_factory=dict)

    def __deepcopy__(self, memo: dict[int, object]) -> Trust:
        """A copy kept apart from the check inherits neither trusted indexes nor memoised work."""
        return Trust(valid=False)


class Scoped(Protocol):
    """What `per_record` needs of a snapshot: the scope of the check it belongs to, if any."""

    index_trust: Trust | None


active_trust: ContextVar[Trust | None] = ContextVar("check_trust", default=None)


@contextmanager
def one_scope() -> Generator[None]:
    """A scope for one pass over records that nothing writes meanwhile; inside a live one, that one serves."""
    held = active_trust.get()
    if held is not None and held.valid:
        yield
        return
    scope = Trust()
    token = active_trust.set(scope)
    try:
        yield
    finally:
        active_trust.reset(token)
        scope.valid = False


def per_active_record[T](record: object, key: tuple[object, ...], compute: Callable[[], T]) -> T:
    """`per_record` for readers that hold no snapshot: they share the active check's memo; aliases may change between checks."""
    scope = active_trust.get()
    if scope is None or not scope.valid:
        return compute()
    return memoised(scope, record, key, compute)


def per_record[T](snapshot: Scoped, record: object, key: tuple[object, ...], compute: Callable[[], T]) -> T:
    """Reuse pure work only within a live check; retaining the record prevents identity reuse."""
    scope = snapshot.index_trust
    if scope is None or not scope.valid:
        return compute()
    return memoised(scope, record, key, compute)


def per_snapshot[T](snapshot: Scoped, key: tuple[object, ...], compute: Callable[[], T]) -> T:
    """Retain state-dependent work only for this snapshot within its live check."""
    scope = snapshot.index_trust
    return compute() if scope is None or not scope.valid else memoised(scope, snapshot, key, compute)


def memoised[T](scope: Trust, record: object, key: tuple[object, ...], compute: Callable[[], T]) -> T:
    identity = id(record), key
    if identity not in scope.memo:
        scope.memo[identity] = record, compute()
    return cast("T", scope.memo[identity][1])
