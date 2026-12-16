"""The shared shapes of the answer proof: what a candidate is judged against, a step and a candidate, where a v1 entry sits in Git and how
to read it at a revision, and the converted option an answer chose."""

from __future__ import annotations

from dataclasses import dataclass, field
lazy from collections.abc import Mapping

import any_yaml

from ogy.convert.coerce import mapping, sequence
from ogy.convert.reader import AREA, LIST_FILES
lazy from ogy.convert.model import Conversion, V1History
lazy from ogy.convert.plan import Plan
lazy from ogy.convert.reader import V1Entry
lazy from ogy.v3.values import Value

PLURAL = {kind: file.removesuffix(".yml") for file, kind in LIST_FILES.items()}


@dataclass(frozen=True)
class Sources:
    """What a candidate is judged against: the identity plan, the conversion so far and the v1 history."""

    plan: Plan
    out: Conversion
    history: V1History
    touched: frozenset[str]  # the entries an existing history event (a ledger removal) already names
    current: Mapping[str, V1Entry]  # every v1 entry as the knowledge base holds it now, by address


@dataclass(frozen=True)
class Step:
    """One answer of a decision and the targets it creates (those absent before it)."""

    answer: dict[str, Value]
    created: tuple[str, ...]
    rev: str = ""  # the commit that wrote the answer
    confirmed: tuple[str, ...] = ()  # targets the answer found written and held as the option prescribes: neither created nor changed
    index: int = 0  # the answer's place among the decision's answers
    shown: tuple[str, ...] = ()  # the ids of the options the owner saw when options were added since; empty when they saw all of today's
    agent: bool = False  # an answer given under a delegation: kept so the next step's before-image is what it left, never emitted


@dataclass(frozen=True)
class Candidate:
    entry: V1Entry
    v3: str
    steps: tuple[Step, ...]  # every step of the run that ends the decision, agent steps included
    notes: dict[int, str] = field(default_factory=dict)  # why an owner answer outside the run was not proven, by answer index

    @property
    def owned(self) -> tuple[Step, ...]:
        """The steps that become events: the owner's."""
        return tuple(step for step in self.steps if not step.agent)

    @property
    def created(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(target for step in self.steps for target in step.created))


def kb_file(address: str) -> tuple[str, str | None] | None:
    """Where a v1 entry sits below the knowledge base and, for a list file, its id there; None for a part or an address with no file."""
    parts = address.split("/")
    if "#" in address or len(parts) not in {3, 4}:
        return None
    base, kind, ident = ("/".join(parts[:-2]), parts[-2], parts[-1]) if len(parts) == 4 else ("constitution", parts[1], parts[2])
    if kind in PLURAL:
        return f"{base}/{PLURAL[kind]}.yml", ident
    return (f"{base}/{AREA}", None) if kind == "area" else (f"{base}/{kind}/{ident}.yml", None)


def kb_path(address: str) -> str | None:
    found = kb_file(address)
    return found[0] if found else None


def raw_entry(history: V1History, rev: str, address: str) -> dict[str, Value] | None:
    """The entry as it was at `rev`; None when the file or the entry was not there. A revision that cannot be read raises LookupError."""
    found = kb_file(address)
    text = history.read(rev, found[0]) if found else None
    data = any_yaml.load(text) if text else None
    if found and found[1] is not None:
        data = (
            next((item for item in data if isinstance(item, dict) and item.get("id") == found[1]), None) if isinstance(data, list) else None
        )
    return data if isinstance(data, dict) else None


def converted_option(out: Conversion, v3: str, chose: Value) -> dict[str, Value]:
    """The converted option an answer chose, or an empty mapping when the converter holds none."""
    options = (mapping(option) for option in sequence(out.entries[v3].get("options")))
    return next((option for option in options if option.get("id") == chose), {})
