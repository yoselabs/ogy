"""`put` refuses a stale pick, an unnamed removal and a reasonless creation, and only for the batch's own writes."""

import pytest
from tests.v3_records import record_answer

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, Value, record_data
from ogy.entries.rules import Rule
from ogy.storage.snapshot import Snapshot
from ogy.write.transactions import preview_batch

OPTIONS: list[Value] = [{"id": "yes", "label": "Yes"}, {"id": "no", "label": "No"}]


def shop(*, chose="yes", answered=None, because=("pain/slip",), options: list[Value] = OPTIONS):
    snapshot = Snapshot()
    snapshot.add(Record({"kind": "pain", "id": "slip", "area": "shop"}))
    snapshot.add(Record({"kind": "term", "id": "gadget", "area": "shop", "says": "a gadget"}))
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "ask",
                "area": "shop",
                "because": list(because),
                "options": options,
                "proposal": {"chose": chose, "why": "w", "heard": "h"},
            }
        )
    )
    if answered:
        record_answer(snapshot, "decision/ask", answered)
    return snapshot


def patch(snapshot: Snapshot, address: str, fields: Value):
    seen = fingerprint(record_data(snapshot.entries[address]))
    batch: Value = {"members": [{"address": address, "patch": fields}], "inspection": {"targets": [{"address": address, "seen": seen}]}}
    return preview_batch(snapshot, batch, preview_only=True)


def create(snapshot: Snapshot, address: str, fields: Value):
    batch: Value = {"members": [{"address": address, "create": fields}], "inspection": {"absent": [address]}}
    return preview_batch(snapshot, batch, preview_only=True)


def rules(result):
    return {finding.variant for finding in result.findings if finding.check == "R1"}


def test_stale_pick_refused_when_chose_is_set_to_something_other_than_the_answer():
    snapshot = shop(chose="no", answered="no")
    assert Rule.STALE_PICK in rules(patch(snapshot, "decision/ask", {"proposal": {"chose": "yes"}}))


def test_legacy_stale_pick_left_as_it_was_is_not_refused():
    snapshot = shop(chose="yes", answered="no")
    assert not rules(patch(snapshot, "decision/ask", {"proposal": {"why": "another reason"}}))


def test_stale_pick_allowed_when_chose_matches_the_answer():
    snapshot = shop(chose="yes", answered="no")
    assert not rules(patch(snapshot, "decision/ask", {"proposal": {"chose": "no"}}))


def test_stale_pick_allowed_when_options_change_or_no_answer_or_untouched():
    snapshot = shop(chose="yes", answered="no")
    assert not rules(patch(snapshot, "decision/ask", {"options": [*OPTIONS, {"id": "later", "label": "Later"}]}))
    assert not rules(patch(shop(chose="yes"), "decision/ask", {"proposal": {"chose": "no"}}))
    assert not rules(patch(snapshot, "term/gadget", {"says": "a new gadget"}))


def test_removal_refused_when_the_label_does_not_name_the_address():
    snapshot = shop()
    options: list[Value] = [{"id": "drop", "label": "Remove an entity", "sets": {"term/gadget": None}}, OPTIONS[1]]
    assert Rule.UNNAMED_REMOVAL in rules(patch(snapshot, "decision/ask", {"options": options}))


@pytest.mark.parametrize("label", ["Remove term/gadget", "Drop the gadget"])
def test_removal_allowed_when_the_label_names_the_address_or_its_last_segment(label):
    options: list[Value] = [{"id": "drop", "label": label, "sets": {"term/gadget": None}}, OPTIONS[1]]
    assert not rules(patch(shop(), "decision/ask", {"options": options}))


def test_removal_already_stored_is_not_refused_again():
    options: list[Value] = [{"id": "drop", "label": "Remove an entity", "sets": {"term/gadget": None}}, OPTIONS[1]]
    snapshot = shop(options=options)
    assert not rules(patch(snapshot, "decision/ask", {"proposal": {"why": "another reason"}}))


def new_decision(because: list[Value] | None) -> dict[str, Value]:
    fields: dict[str, Value] = {"area": "shop", "options": OPTIONS}
    return {**fields, "because": because} if because is not None else fields


def test_create_without_a_reason_refused():
    assert Rule.CREATE_NEEDS_REASON in rules(create(shop(), "decision/fresh", new_decision(None)))
    assert Rule.CREATE_NEEDS_REASON in rules(create(shop(), "decision/fresh", new_decision(["term/gadget"])))


def test_create_citing_a_pain_or_a_grounded_decision_allowed():
    assert not rules(create(shop(), "decision/fresh", new_decision(["pain/slip"])))
    assert not rules(create(shop(), "decision/fresh", new_decision(["decision/ask"])))


def test_creating_a_pain_is_exempt():
    assert not rules(create(shop(), "pain/fresh", {"area": "shop"}))
