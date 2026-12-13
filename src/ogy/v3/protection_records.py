"""Proposed slice 12 records supplied by a trusted snapshot, never by candidate YAML."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from ogy.v3.inspection_records import DisplayedBinding
    from ogy.v3.model import ApprovalClaim, EffectiveAnswer, Value


@dataclass(frozen=True)
class Grant:
    id: str
    by: str
    to: str
    decisions: tuple[str, ...]
    effective: bool = True


@dataclass(frozen=True)
class Receipt:
    cards: tuple[str, ...]
    meaning: str
    targets: tuple[DisplayedBinding, ...]
    effects: str
    authority: str
    by: str


@dataclass(frozen=True)
class Authority:
    owner: str = ""
    speaker: str = ""
    grants: tuple[Grant, ...] = ()
    receipts: tuple[Receipt, ...] = ()


@dataclass(frozen=True)
class AnswerEvent:
    answer: EffectiveAnswer
    by: str
    delegated: str = ""
    condition: Literal["effective", "pending"] = "effective"


@dataclass(frozen=True)
class ProtectedBatch:
    members: Value
    answers: tuple[AnswerEvent, ...] = ()
    claims: tuple[ApprovalClaim, ...] = ()
    receipt: Receipt | None = None
