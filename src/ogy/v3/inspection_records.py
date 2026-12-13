"""Inspection values shared by freshness and protected-meaning validation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class InspectedTarget:
    address: str
    seen: str


@dataclass(frozen=True)
class DisplayedBinding:
    address: str
    seen: str
    path: tuple[str, ...] = ()
    decision: str = ""
    option: str = ""


@dataclass(frozen=True)
class Inspection:
    targets: tuple[InspectedTarget, ...] = ()
    absent: tuple[str, ...] = ()
    bindings: tuple[DisplayedBinding, ...] = ()
