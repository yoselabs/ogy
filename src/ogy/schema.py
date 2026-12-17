"""Schema types shared by entry and sparse-patch validation."""

from __future__ import annotations

from typing import Literal, Self

type ReferenceRole = Literal["reference", "reason", "area", "patch", "timer", "read", "write"]


class Reference(str):
    """A scalar form with compiled reference semantics, shared by validation and traversal."""

    role: ReferenceRole
    multiple: bool
    kinds: tuple[str, ...]
    part: str
    parent: bool
    alternatives: tuple[str, ...]
    sources: dict[str, tuple[tuple[str, ...], str]] | None

    def __new__(
        cls,
        form: str,
        *,
        role: ReferenceRole = "reference",
        parent: bool = False,
        sources: dict[str, tuple[tuple[str, ...], str]] | None = None,
    ) -> Self:
        result = super().__new__(cls, form)
        tag, _, rest = form.partition(":")
        kinds, _, part = rest.partition(":")
        result.role = role
        result.multiple = tag in {"links", "links-or", "reason"}
        result.kinds = ("pain", "decision") if tag == "reason" else tuple(kinds.split("|")) if kinds and "-or" not in tag else ()
        result.part = part
        result.parent = parent
        result.alternatives = tuple(rest.split("|")) if "-or" in tag else ()
        result.sources = sources
        return result


IDENTITY = frozenset({"id", "kind", "area"})  # the fields every entry names; a patch never changes them

COMMON = {
    "id": "id",
    "kind": "text",
    "area": Reference("id", role="area"),
    "says": "text",
    "because": Reference("reason", role="reason"),
    "src": "list:Source",
}
# The entry-route kinds, once: each names the kinds its source may be (and the fields it may name); `Entry.kind` is their keys, in order.
ENTRY_SOURCES: dict[str, tuple[tuple[str, ...], str]] = {
    "start": (("actor",), ""),
    "interaction": (("actor",), ""),
    "event": (("flow", "term"), "outcomes|states"),
    "schedule": (("parameter",), ""),
}

SHAPES: dict[str, dict[str, str]] = {
    "area": {},
    "term": {"avoid": "texts", "facts": "map:Fact", "states": "map:State"},
    "pain": {"wanted": "text"},
    "actor": {"nature": "enum:human,ai,program,unknown"},
    "parameter": {"value": "value", "unit": "text?", "verify": "list:Contract"},
    "decision": {
        "options": "list:Option",
        "proposal": "Proposal",
        "applies_to": Reference("links"),
        "uses": Reference("links:parameter"),
        "verify": "list:Contract",
    },
    "flow": {"steps": "list:Step", "entries": "list:Entry"},
    "Source": {"location": "text", "revision": "text?"},
    "Fact": {"says": "text", "source": Reference("link:actor"), "reads": Reference("links:term:facts", role="read")},
    "State": {"says": "text", "initial": "bool", "terminal": "bool"},
    "Option": {
        "id": "id",
        "label": "text",
        "sets": Reference("patches", role="patch"),
        "delegates": "Grant",
        "defers": Reference("links"),
        "accepts": "list:Acceptance",
    },
    "Acceptance": {"call": Reference("link:flow:steps"), "reviewed": "Step", "obligations": "list:Obligation"},
    "Obligation": {
        "kind": "enum:handling,description,timing",
        "result": Reference("link-or:failure|silence|results"),
        "reviewed": "Outcome",
    },
    "Proposal": {"chose": "text?", "why": "text", "heard": "text"},
    "Grant": {"targets": Reference("links:decision|area"), "when": "Condition"},
    "Step": {
        "id": "id",
        "who": Reference("link:actor"),
        "does": "text",
        "to": Reference("link:actor|flow"),
        "waits": "bool",
        "uses": Reference("links:parameter"),
        "reads": Reference("links:term:facts", role="read"),
        "writes": Reference("links:term:facts", role="write"),
        "mode": "enum:automatic,choice,call,unknown",
        "outcomes": "list:Outcome",
    },
    "Outcome": {
        "id": "id",
        "label": "text",
        "to": "Destination",
        "when": "Condition",
        "after": Reference("link:parameter", role="timer"),
        "reads": Reference("links:term:facts", role="read"),
        "writes": Reference("links:term:facts", role="write"),
        "moves": "list:Move",
        "covers": Reference("links-or:failure|silence"),
    },
    "Condition": {"text": "text", "uses": Reference("links:parameter"), "reads": Reference("links:term:facts|states", role="read")},
    "Move": {"from": Reference("links:term:states"), "to": Reference("link:term:states")},
    "Entry": {
        "id": "id",
        "kind": "enum:" + ",".join(ENTRY_SOURCES),
        "source": Reference("link", sources=ENTRY_SOURCES),
        "to": Reference("link:flow:steps", parent=True),
        "via": "text",
        "when": "Condition",
    },
    "Contract": {"runner": "text", "inputs": Reference("links")},
    "Destination": {
        "step": Reference("link:flow:steps", parent=True),
        "flow": Reference("link:flow"),
        "actor": Reference("link:actor"),
        "complete": "text",
        "decision": Reference("link:decision"),
    },
}
KINDS = tuple(name for name in SHAPES if name.islower())


def fields_of(shape: str, *, strict: bool = True) -> dict[str, str]:
    """The fields of an entry kind (with the common ones) or a nested shape, as an independent map; an unknown shape is a
    `KeyError`, or no fields when not `strict`."""
    declared = SHAPES[shape] if strict else SHAPES.get(shape, {})
    return {**COMMON, **declared} if shape in KINDS else dict(declared)


REQUIRED = {
    "Contract": {"runner"},
    "Answer": {"chose"},
    "Acceptance": {"call", "reviewed", "obligations"},
    "Obligation": {"kind", "result"},
    "Option": {"id"},
    "Grant": {"targets"},
    "Step": {"id"},
    "Outcome": {"id"},
    "Entry": {"id", "kind"},
}
