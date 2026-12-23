"""A pain owes a guard or a stated reason none can exist (C7b)."""

import pytest

from ogy.check.checks import check
from ogy.entries.model import Record
from ogy.storage.snapshot import Snapshot

REASON = "no program sees it; a reader must check the wording by hand"


def build(*options, because=("pain/slip",)):
    snapshot = Snapshot()
    snapshot.add(Record({"kind": "pain", "id": "slip", "area": "shop"}))
    if options:
        snapshot.add(Record({"kind": "decision", "id": "prevent", "area": "shop", "because": list(because), "options": list(options)}))
    return {f.subject for f in check(snapshot) if f.check == "C7b"}


@pytest.mark.parametrize(
    ("options", "flagged"),
    [
        pytest.param([{"id": "refuse", "label": "put refuses a stale chose"}, {"id": "not-now"}], False, id="guard-named"),
        pytest.param([{"id": "add-test", "label": "a property test"}, {"id": "other", "label": "x"}], False, id="test-named"),
        pytest.param([{"id": "unguardable", "label": REASON}, {"id": "not-now"}], False, id="unguardable-with-reason"),
        pytest.param([{"id": "unguardable"}, {"id": "not-now"}], True, id="bare-unguardable"),
        pytest.param([{"id": "unguardable", "label": "unguardable"}, {"id": "later", "label": "later"}], True, id="unguardable-no-reason"),
        pytest.param([{"id": "not-now", "label": "not now"}, {"id": "later", "label": "a check, later"}], False, id="check-in-label"),
        pytest.param([{"id": "not-now", "label": "not now"}, {"id": "keep", "label": "leave it"}], True, id="no-guard"),
    ],
)
def test_guard_options_decide_the_pain(options, flagged):
    """A citing decision with a guard option or a reasoned `unguardable` clears the pain; anything else leaves it flagged."""
    assert build(*options) == ({"pain/slip"} if flagged else set())


def test_uncited_pain_is_flagged():
    assert build() == {"pain/slip"}


def test_decision_not_citing_the_pain_does_not_guard_it():
    assert build({"id": "refuse", "label": "put refuses it"}, because=("pain/other",)) == {"pain/slip"}
