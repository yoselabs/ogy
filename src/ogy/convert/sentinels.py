"""A v1 literal that v3 reads as one of its own markers is listed, never coerced silently.

v3 reads the text `unknown` as unresolved where a field admits it, and a lone `{fill: name}` mapping as a fill. A converter that
writes such a literal verbatim changes its meaning on the way back in. The unresolved values the converter itself writes are the
`UNKNOWN` constant (a plain text of its own class); any other text or mapping that v3 reads as a marker came from v1."""

from __future__ import annotations

lazy from collections.abc import Iterator

from ogy.convert.model import Loss
from ogy.convert.rows import cut_row
from ogy.v3.model import validate_entry
from ogy.v3.values import FillValue, Unresolved
lazy from ogy.v3.values import Value


class Intended(str):
    """The unresolved marker the converter writes on purpose."""


UNKNOWN = Intended("unknown")


def strip(found: Value) -> Value:
    """The same value with every intended marker as plain text."""
    if isinstance(found, dict):
        return {key: strip(item) for key, item in found.items()}
    if isinstance(found, list):
        return [strip(item) for item in found]
    return str(found) if isinstance(found, Intended) else found


def collisions(
    body: Value, typed: Value, path: tuple[str, ...] = (), trail: tuple[object, ...] = ()
) -> Iterator[tuple[tuple[str, ...], tuple[object, ...]]]:
    """Each place where v3 reads a marker that the converter did not write, with the nodes on the way down to it."""
    if typed is Unresolved.UNKNOWN or isinstance(typed, FillValue):
        if not isinstance(body, Intended):
            yield path, trail
        return
    below = (*trail, body)
    if isinstance(body, dict) and isinstance(typed, dict):
        for key, item in body.items():
            if key in typed:
                yield from collisions(item, typed[key], (*path, key), below)
    elif isinstance(body, list) and isinstance(typed, list):
        for index, (item, read) in enumerate(zip(body, typed, strict=False)):
            yield from collisions(item, read, (*path, str(index)), below)


def sentinel_losses(v1: str, kind: str, body: dict[str, Value], within: object | None = None) -> list[Loss]:
    """One loss per place v3 reads a v1 literal as a marker; `within` keeps only those inside one part of the body."""
    typed = validate_entry(strip(body)).data
    why = "v3 reads this literal as its own unresolved or fill marker, so the value does not survive a re-read."
    return [
        Loss(v1, ".".join(path), cut_row(kind, "", why), "unknown")
        for path, trail in collisions(body, typed)
        if within is None or any(node is within for node in trail)
    ]
