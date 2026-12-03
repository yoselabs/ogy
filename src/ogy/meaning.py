"""What a kind file declares as carrying meaning, and the one place every reader of an entry's meaning reads it: the fingerprint
(`ogy.snapshot`), what a writer is shown (`ogy.seen`), the review card's lines under each option (`ogy.optioncard`), the
comparison of two options and the trial of each option (`ogy.trial`). A declared field carries meaning unless the kind file
marks it a `note`; the common fields of `ontology.yml` are declared the same way. No reader keeps a list of fields of its own.

An option's effect is its meaning less its sentence: the sentence (`label`) says the option in words, the other meaning fields
(`sets`, `delegates`) are what choosing it does.

Built here: decision software/writes/decision/option-effects-declared."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.kinds import FieldSpec, Kind


def notes(fields: Mapping[str, FieldSpec]) -> set[str]:
    """The declared fields that carry no meaning: a change to one is no change to what the entry means."""
    return {name for name, spec in fields.items() if spec.note}


def meaning(fields: Mapping[str, FieldSpec]) -> list[str]:
    """The declared fields that carry meaning, by name."""
    return sorted(name for name, spec in fields.items() if not spec.note)


def effects(kind: Kind) -> list[str]:
    """What an entry of the kind does when chosen: its meaning fields less its sentence (an option: `sets`, `delegates`)."""
    return [name for name in meaning(kind.fields) if name != kind.sentence]


def effect(kind: Kind, fields: Mapping[str, object]) -> dict[str, object]:
    """The effect fields an entry of the kind gives, `{field: value}`; empty when it gives none (an option that is words only)."""
    return {name: fields[name] for name in effects(kind) if fields.get(name) not in (None, {}, [])}
