"""What an entry merged into another of its id lends to the host: sources, reasons and what its kind can give; the rest is listed."""

from __future__ import annotations

from ogy.convert.coerce import value, words
from ogy.convert.common import reasons, sources
from ogy.convert.model import Note
from ogy.convert.tracker import Tracker
lazy from ogy.convert.links import Context
lazy from ogy.convert.reader import V1Entry
lazy from ogy.v3.values import Value

MERGED_MARK = "Merged"  # `says — Merged <kind>: <sentence>`: a v3 entry has one `says`, so a merged-in sentence follows the host's


def constrained(tr: Tracker, ctx: Context) -> tuple[list[str], list[str]]:
    """The references a rule's `constrains` resolves to, and the links with no v3 entry."""
    kept: list[str] = []
    dropped: list[str] = []
    for link in words(tr.take("constrains")):
        ref = ctx.ref(link)
        if ref is None:
            dropped.append(link)
        else:
            kept.append(ref)
    return kept, dropped


def join_list(data: dict[str, Value], name: str, more: list[Value]) -> None:
    """The host's list with what the merged entry lends, each item once."""
    found: list[Value] = []
    for item in [*data.get(name, []), *more]:  # type: ignore[misc]
        if item not in found:
            found.append(item)
    if found:
        data[name] = value(found)


def lend(data: dict[str, Value], other: V1Entry, host: str, ctx: Context) -> None:
    """Add what `other` lends to the host's `data`; its sentence and every other field stay listed as losses."""
    tr = Tracker(other.data, other.address, other.kind, ctx.sink)
    tr.take("id")
    tr.wait("agreed")
    sentence = tr.take("says")
    if isinstance(sentence, str) and sentence.strip():  # v3 has one `says` per entry: the other sentence is carried whole, marked
        data["says"] = f"{data.get('says', '')} — {MERGED_MARK} {other.kind}: {' '.join(sentence.split())}".removeprefix(" — ")
        ctx.sink.notes.append(
            Note(other.address, f"its sentence is carried whole in the `says` of {host}, after `{MERGED_MARK} {other.kind}:`")
        )
    because = reasons(tr, ctx, "because")
    if other.kind == "principle":
        why = tr.take("why")
        target = ctx.ref(why) if isinstance(why, str) else None
        if target is not None and target.split("/")[0] in {"pain", "decision"}:
            because.append(target)
        elif why:
            tr.lose(
                "why", "A principle's why is text, or a reference beside its `because`; v3 `because` keeps the references of `because`."
            )
    join_list(data, "because", [reason for reason in because if reason != host])  # a reason naming the host is a self-reference
    join_list(data, "src", list(sources(tr.take("src"))))
    if other.kind == "rule":
        applies, dropped = constrained(tr, ctx)
        tr.partial("constrains", value(dropped), "A rule constrains entries; these have no converted v3 entry to apply to.")
        join_list(data, "applies_to", list(applies))
    if other.kind == "term" and host.startswith("term/") and tr.has("avoid"):
        join_list(data, "avoid", [str(word) for word in tr.take("avoid")])  # type: ignore[union-attr]
    if other.kind == "term":
        word = tr.take("word")
        if isinstance(word, str) and word != other.ident:
            tr.lose("word", "In v3 the canonical word is the id; the v1 word differs from it.")
    tr.finish(top=True)
