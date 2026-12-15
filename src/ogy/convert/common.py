"""Mapping steps every kind shares: sources, reasons and the field a v1 name renames."""

from __future__ import annotations

from ogy.convert.coerce import value, words
from ogy.convert.model import Loss
from ogy.convert.rows import cut_row
from ogy.convert.tracker import Tracker, show
lazy from ogy.convert.links import Context
lazy from ogy.v3.values import Value


def sources(raw: Value) -> list[dict[str, Value]]:
    """v1 `code:<path>#<symbol>` and `doc:<commit>:<path>#<anchor>` items as v3 Source records."""
    found: list[dict[str, Value]] = []
    for item in raw if isinstance(raw, list) else []:
        text = str(item)
        scheme, _, rest = text.partition(":")
        if scheme == "doc" and ":" in rest:
            revision, _, location = rest.partition(":")
            found.append({"location": location, "revision": revision})
        else:
            found.append({"location": rest or text, "revision": "unknown"})
    return found


def reasons(tr: Tracker, ctx: Context, *names: str) -> list[str]:
    """Pain and decision references from the named link fields; links to anything else are named in the loss report."""
    kept: list[str] = []
    dropped: list[str] = []
    for name in names:
        for link in words(tr.take(name)):
            target = ctx.reasons([link])
            if target:
                kept.extend(target)
            else:
                dropped.append(link)
    if dropped:
        ctx.sink.losses.append(
            Loss(
                tr.address,
                "because",
                cut_row(tr.kind, "because", "A reason is a pain or decision; these targets are neither or are not converted."),
                show(value(dropped)),
            )
        )
    return list(dict.fromkeys(kept))


def common(tr: Tracker, ctx: Context) -> dict[str, Value]:
    """says, src and because: the fields almost every v3 kind carries."""
    data: dict[str, Value] = {}
    says = tr.take("says")
    if isinstance(says, str):
        data["says"] = says
    if tr.has("src"):
        data["src"] = value(sources(tr.take("src")))
    because = reasons(tr, ctx, "because")
    if because:
        data["because"] = value(because)
    return data
