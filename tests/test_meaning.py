"""Every field a kind file declares as carrying meaning is read by the readers of an entry's meaning, and no note is: one case per
declared field of every kind, on the tool library (which fills every field). Changing a meaning field changes what a writer is
shown (`ogy show`'s fingerprint, `--seen`); changing an option's effect field changes the review card's lines under it and makes
the option one the trial tries (rule software/writes/rule/option-effects-declared)."""

from dataclasses import replace
from datetime import datetime, timedelta

import pytest
from tests.test_tool_library import read

from ogy.kinds import Holds
from ogy.meaning import effect, effects, meaning
from ogy.optioncard import then_lines
from ogy.seen import shown_print
from ogy.settle import settling_of
from ogy.snapshot import Snapshot
lazy from ogy.model import Address, Entry

SNAPSHOT, _ = read()
ONTOLOGY = SNAPSHOT.ontology


def changed(value: object) -> object:
    """Another value of the same shape."""
    match value:
        case bool():
            found: object = not value
        case int() | float():
            found = value + 1
        case datetime():
            found = value + timedelta(days=1)
        case str():
            found = f"{value} more"
        case list():
            found = [*value, "more"]
        case dict():
            found = {**value, "more": None}
        case _:
            found = "more"
    return found


def holder(kind: str, field: str) -> tuple[Address, int | None]:
    """An entry of the kind that gives the field, or (for a list part) its parent and the index of the item that gives it."""
    found = ONTOLOGY.get(kind)
    assert found is not None
    if found.holding is Holds.LIST:
        for address, entry in sorted(SNAPSHOT.entries.items()):
            items = entry.fields.get(found.key or "")
            for index, item in enumerate(items if isinstance(items, list) else []):
                if isinstance(item, dict) and item.get(field) is not None:
                    return address, index
    for address, entry in sorted(SNAPSHOT.entries.items()):
        if address.kind == kind and entry.fields.get(field) is not None:
            return address, None
    why = f"the tool library gives no {kind}.{field}"
    raise AssertionError(why)


def with_field(kind: str, field: str) -> tuple[Snapshot, Address]:
    """The tool library with one value of the field changed, and the entry that holds it."""
    address, index = holder(kind, field)
    fields = dict(SNAPSHOT.entries[address].fields)
    if index is None:
        fields[field] = changed(fields[field])
    else:
        part = ONTOLOGY.get(kind)
        key = part.key if part and part.key else ""
        given = fields[key]
        assert isinstance(given, list)
        items = [dict(item) for item in given]
        items[index][field] = changed(items[index][field])
        fields[key] = items
    entry: Entry = replace(SNAPSHOT.entries[address], fields=fields)
    return Snapshot(ONTOLOGY, {**SNAPSHOT.entries, address: entry}, []), address


def declared(*, note: bool) -> list[tuple[str, str]]:
    """Every (kind, field) a kind file declares, meaning or note, that the tool library gives."""
    found = []
    for name, kind in sorted(ONTOLOGY.kinds.items()):
        wanted = set(meaning(kind.fields)) ^ (set(kind.fields) if note else set())
        found += [(name, field) for field in sorted(wanted) if f"{name}.{field}" not in UNEXERCISED]
    return found


UNEXERCISED = {"proposal.at", "answer.follow", "decision.changes", "workflow.details"}  # tests/test_tool_library.py says why
COMMON = [  # each common field that carries meaning, on the first entry that gives it
    (next(a.kind for a, e in sorted(SNAPSHOT.entries.items()) if e.fields.get(field) is not None), field)
    for field in meaning(ONTOLOGY.common)
]


@pytest.mark.parametrize(("kind", "field"), [*declared(note=False), *COMMON])
def test_a_change_to_a_meaning_field_changes_what_a_writer_is_shown(kind: str, field: str) -> None:
    after, address = with_field(kind, field)
    assert shown_print(after, address) != shown_print(SNAPSHOT, address)


@pytest.mark.parametrize(("kind", "field"), declared(note=True))
def test_a_change_to_a_note_leaves_the_agreed_fingerprint(kind: str, field: str) -> None:
    after, address = with_field(kind, field)
    assert after.agreed_print(address) == SNAPSHOT.agreed_print(address)


OPTION = settling_of(SNAPSHOT)


@pytest.mark.parametrize("field", effects(ONTOLOGY.kinds[OPTION.option]) if OPTION else [])
def test_every_effect_field_of_an_option_prints_on_its_card_and_is_tried(field: str) -> None:
    assert OPTION is not None
    after, address = with_field(OPTION.option, field)
    assert then_lines(after, OPTION, address, {}) != then_lines(SNAPSHOT, OPTION, address, {})
    kind = ONTOLOGY.kinds[OPTION.option]
    alone = {field: SNAPSHOT.entries[address].fields[field]}
    assert effect(kind, alone) == alone  # an option giving only this field acts: the trial tries it


def test_an_option_label_is_its_words_not_its_effect() -> None:
    assert OPTION is not None
    kind = ONTOLOGY.kinds[OPTION.option]
    assert kind.sentence not in effects(kind)
    assert effect(kind, {kind.sentence or "": "words only"}) == {}
