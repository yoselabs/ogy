"""How a kind says its entries are tracked and what each link enters into the build hash: the `tracked` line, the `input` of a
link field (`content`, `address`, picked fields or parts, or `none` with a written reason) and the parent read (`^`).

Built here: decision software/ontology/decision/which-kinds-need-proof, answered every-kind-says-how-it-is-tracked.
Built here: decision software/ontology/decision/links-read-unless-reasoned, answered read-unless-reasoned.
"""

from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

PARENT_INPUT = "^"  # the key of a kind's `input` that reads the entry's parent: a row reads its step, a step its workflow


class Track(StrEnum):
    """How a change to an entry of the kind is noticed (decision software/ontology/decision/which-kinds-need-proof)."""

    PROOF = "proof"  # built, and tests witness it
    PLACE = "place"  # built, and a named place in code witnesses it (a proof item `code:<path>#<symbol>`)
    CARRIED = "carried"  # no code unit of its own: built by what reads it
    REASON = "reason"  # a why: nothing in code; what follows from it (`followed_by`) is re-read


def _written(value: str) -> str:
    if not value.strip():
        msg = "a reason is written"
        raise ValueError(msg)
    return value


class Record(BaseModel):
    """`tracked: {record: "<reason>"}`: the kind builds nothing itself, and says why."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    record: str

    _why = field_validator("record")(_written)


class Unread(BaseModel):
    """`input: {none: "<reason>"}`: a link nobody reads, with the reason (decision
    software/ontology/decision/links-read-unless-reasoned, answered read-unless-reasoned)."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    none: str

    _why = field_validator("none")(_written)


class Input(StrEnum):
    """How a link enters the build hash of the entry that holds it (as in Bazel and Make); never the meaning fingerprint."""

    NONE = "none"  # the default: a change to the target, or a relink of a note field, is no work
    ADDRESS = "address"  # the target's address: a relink of a note field is work (any other field has it in the meaning)
    CONTENT = "content"  # the target's content, its build hash without proofs: a change in the target is work


class Picked(BaseModel):
    """A narrower input: only these fields of each target (`fields: [pin]`, a dependency's pin and not its description), or
    only the addresses of these parts of each target (`parts: [choice]`, the choices of a served step). In `input_from`,
    `address: true` also reads the addresses of the entries that link here (a rule reads who satisfies it)."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    fields: tuple[str, ...] = ()
    parts: tuple[str, ...] = ()
    address: bool = False

    @model_validator(mode="after")
    def _one(self) -> Self:
        if self.fields and self.parts:
            msg = "a picked input names fields or parts, one of them"
            raise ValueError(msg)
        if not (self.fields or self.parts or self.address) or (self.parts and self.address):
            msg = "a picked input names fields, or parts, or addresses (alone or with fields)"
            raise ValueError(msg)
        return self
