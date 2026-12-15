"""Mapping steps every kind shares: sources, reasons and the field a v1 name renames."""

from __future__ import annotations

from ogy.convert.coerce import value, words
from ogy.convert.sentinels import UNKNOWN
lazy from ogy.convert.links import Context
lazy from ogy.convert.tracker import Tracker
lazy from ogy.v3.values import Value


def sources(raw: Value) -> list[dict[str, Value]]:
    """v1 `code:<path>#<symbol>` and `doc:<commit>:<path>#<anchor>` items as v3 Source records. Any other text is kept verbatim as the
    location (a URL keeps its scheme): the converter decodes only the encodings it knows."""
    found: list[dict[str, Value]] = []
    for item in raw if isinstance(raw, list) else []:
        text = str(item)
        if text.startswith("doc:") and ":" in text[4:]:
            revision, _, location = text[4:].partition(":")
            found.append({"location": location, "revision": revision})
        elif text.startswith("code:"):
            found.append({"location": text[5:], "revision": UNKNOWN})
        else:
            found.append({"location": text, "revision": UNKNOWN})
    return found


def reasons(tr: Tracker, ctx: Context, *names: str) -> list[str]:
    """Pain and decision references from the named link fields; links to anything else are named in the loss report."""
    kept: list[str] = []
    for name in names:
        dropped: list[str] = []
        for link in words(tr.take(name)):
            target = ctx.reasons([link])
            if target:
                kept.extend(target)
            else:
                dropped.append(link)
        tr.partial(name, value(dropped), "A reason is a pain or decision; these targets are neither or are not converted.")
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
