"""What counts as one field changed by two sides (entries/fields.py), case by case."""

import pytest

from ogy.entries.fields import same_field_changed
from ogy.entries.values import Unresolved

GONE = Unresolved.MISSING


@pytest.mark.parametrize(
    ("left", "right"),
    [
        ({("says",): "One."}, {("says",): "One."}),
        ({("facts", "age"): GONE}, {("facts", "age", "note"): "New."}),
        ({("facts",): GONE}, {("facts", "size", "says"): "Size."}),
        ({("facts",): None}, {("facts", "age", "says"): "Years."}),
        ({("facts", "age"): "text"}, {("facts", "age", "says"): "Years."}),
    ],
    ids=["same path", "added under a removed part", "added under a removed mapping", "set to null around", "replaced around"],
)
def test_one_field(left, right):
    assert same_field_changed(left, right)
    assert same_field_changed(right, left)


@pytest.mark.parametrize(
    ("left", "right"),
    [
        ({("says",): "One."}, {("unit",): "days"}),
        ({("facts",): {}}, {("facts", "size", "says"): "Size."}),
        ({("facts",): {}}, {("facts",): {}}),
        ({("facts", "age", "says"): "Years."}, {("facts", "size", "says"): "Size."}),
    ],
    ids=["two fields", "a mapping only required", "both add a mapping", "two parts"],
)
def test_two_fields(left, right):
    assert not same_field_changed(left, right)
    assert not same_field_changed(right, left)
