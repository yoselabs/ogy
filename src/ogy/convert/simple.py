"""Kinds that map almost one to one: area, term, pain, actor, quantity, enum and the dependency that is an outside actor."""

from __future__ import annotations

from ogy.convert.common import common
from ogy.convert.model import Note
lazy from ogy.convert.links import Context
lazy from ogy.convert.reader import V1Entry
lazy from ogy.convert.tracker import Tracker
lazy from ogy.v3.values import Value


def convert_area(tr: Tracker, ctx: Context) -> dict[str, Value]:
    data = common(tr, ctx)
    tr.lose("unlike", "An area's `unlike` text (what belongs in a neighbouring area) has no v3 field; `says` bounds the topic.")
    return data


def convert_term(tr: Tracker, ctx: Context) -> dict[str, Value]:
    data = common(tr, ctx)
    if tr.has("avoid"):
        data["avoid"] = [str(word) for word in tr.take("avoid")]  # type: ignore[union-attr]
    word = tr.take("word")
    if isinstance(word, str) and word != tr.address.rsplit("/", 1)[-1]:
        tr.lose("word", "In v3 the canonical word is the id; the v1 word differs from it.")
    return data


def convert_actor(tr: Tracker, ctx: Context) -> dict[str, Value]:
    data = common(tr, ctx)
    nature = tr.take("nature")
    if nature in {"human", "ai", "program"}:
        data["nature"] = nature
    elif nature is not None:
        tr.lose("nature", "v3 actors are human, ai or program; this nature names none of them.")
    return data


def convert_dependency(tr: Tracker, ctx: Context) -> dict[str, Value]:
    """A dependency with no pin is outside behavior: an actor that is a program (§9). The owner reviews that reading in 4b."""
    data = convert_actor(tr, ctx)
    data["nature"] = "program"
    ctx.sink.notes.append(Note(tr.address, "dependency read as an outside actor (nature program); the §9 row also allows a cut"))
    return data


def convert_quantity(tr: Tracker, ctx: Context) -> dict[str, Value]:
    data = common(tr, ctx)
    if tr.has("is"):
        data["value"] = tr.take("is")
    if tr.has("unit"):
        data["unit"] = tr.take("unit")
    return data


def convert_enum(tr: Tracker, ctx: Context) -> dict[str, Value]:
    data = common(tr, ctx)
    if tr.has("members"):
        data["value"] = [str(member) for member in tr.take("members")]  # type: ignore[union-attr]
        data["unit"] = "one of"
    return data


CONVERTERS = {
    "area": convert_area,
    "term": convert_term,
    "pain": common,
    "actor": convert_actor,
    "dependency": convert_dependency,
    "quantity": convert_quantity,
    "enum": convert_enum,
}


def convert_simple(entry: V1Entry, tr: Tracker, ctx: Context) -> dict[str, Value]:
    tr.wait("agreed")
    return CONVERTERS[entry.kind](tr, ctx)
