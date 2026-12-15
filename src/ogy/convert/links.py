"""Typed references: a v1 address read as a v3 reference, with the part suffix a nested record needs."""

from __future__ import annotations

from dataclasses import dataclass, field

from ogy.convert.model import OPEN, Gate, IdentityRow
lazy from ogy.convert.plan import Plan
lazy from ogy.convert.reader import V1Entry
lazy from ogy.convert.tracker import Sink

PART_SCOPES = {"attribute": "facts", "attr": "facts", "state": "states"}


@dataclass
class Context:
    """What a mapper may ask: the identity plan, the pain each goal merged into, and the sink for losses."""

    plan: Plan
    sink: Sink
    goal_pain: dict[str, str] = field(default_factory=dict)
    transitions: dict[str, tuple[list[str], str]] = field(default_factory=dict)
    rows: list[IdentityRow] = field(default_factory=list)
    performed: dict[str, str] = field(default_factory=dict)  # transition -> the workflow whose outcome performs it
    ends: dict[str, dict[str, str]] = field(default_factory=dict)
    orders: dict[str, int | float] = field(default_factory=dict)
    created: set[str] = field(default_factory=set)
    entries: list[V1Entry] = field(default_factory=list)
    used_ends: set[tuple[str, str]] = field(default_factory=set)
    gate: Gate = OPEN

    def ref(self, address: str) -> str | None:
        """A v3 reference for a v1 address, or None when the target is cut, refused or a part with no qualified key."""
        parts = address.split("/")
        width = 3 if parts[0] == "constitution" else 4
        if len(parts) < width:
            return None
        head = "/".join(parts[:width])
        rest = parts[width:]
        if parts[width - 2] == "goal":
            target = self.goal_pain.get(head)
            return target if not rest and target else None
        target = self.plan.v3(head)
        if target is None:
            return None
        if not rest:
            return target
        return part_ref(target, parts[width - 2], rest)

    def reasons(self, links: list[str]) -> list[str]:
        """Pain and decision references only; any other target is named in the loss report."""
        found: list[str] = []
        for link in links:
            target = self.ref(link)
            if target is not None and target.split("/")[0] in {"pain", "decision"}:
                found.append(target)
        return found


def part_ref(target: str, kind: str, rest: list[str]) -> str | None:
    if kind == "entity" and len(rest) == 2 and rest[0] in PART_SCOPES:
        return f"{target}#{PART_SCOPES[rest[0]]}/{rest[1]}"
    if kind == "workflow" and len(rest) == 2 and rest[0] == "step":
        return f"{target}#steps/{rest[1]}"
    if kind == "workflow" and len(rest) == 4 and rest[0] == "step" and rest[2] in {"case", "choice"}:
        return f"{target}#outcomes/{rest[1]}/{rest[3]}"
    return None
