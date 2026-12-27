"""One typed binding sequence serves candidate, history and review surfaces."""

from copy import deepcopy

import pytest

from ogy.check import work
from ogy.entries import field_fills
from ogy.entries.model import ShapeError, Value
from ogy.events import history_writes
from ogy.review import review_cards, review_history
from ogy.write import answers, transactions


def test_binding_consumers_share_the_binding_sequence():
    assert transactions.bind_supplied is field_fills.bind_supplied
    for consumer in (answers, history_writes, review_cards, review_history, work):
        assert consumer.bind_options is field_fills.bind_options


def test_shared_binding_tracks_names_across_alternatives_without_mutating_templates():
    templates: list[dict[str, Value]] = [
        {"id": "days", "sets": {"parameter/hold": {"value": {"fill": "duration"}}}},
        {"id": "none"},
    ]
    before = deepcopy(templates)
    bound = field_fills.bind_supplied(templates, "Option", {"duration": 3})
    assert bound[0].data == {"id": "days", "sets": {"parameter/hold": {"value": 3}}}
    assert bound[1].data == {"id": "none"}
    assert len(bound[0].supplied) == 1 and bound[1].supplied == ()
    assert templates == before


@pytest.mark.parametrize("supplied", [{"flag": 1}, {"unused": True}])
def test_shared_binding_refuses_wrong_types_and_unused_names(supplied):
    with pytest.raises(ShapeError):
        field_fills.bind_supplied(
            [{"id": "wait", "sets": {"flow/launch": {"steps": [{"id": "spawn", "waits": {"fill": "flag"}}]}}}], "Option", supplied
        )
