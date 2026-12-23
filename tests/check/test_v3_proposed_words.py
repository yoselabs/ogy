"""A live entry that uses a still-proposed word is refused at `put` and hinted by `check`; proposals citing proposals are not."""

from tests.v3_records import record_answer

from ogy.check.checks import check
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, Value, record_data
from ogy.entries.rules import Rule
from ogy.storage.snapshot import Snapshot
from ogy.write.transactions import preview_batch

OPTIONS: list[Value] = [{"id": "yes", "label": "Yes"}, {"id": "no", "label": "No"}]
FLOW: dict[str, Value] = {
    "kind": "flow",
    "area": "shop",
    "because": ["pain/slip"],
    "says": "sell it",
    "steps": [{"id": "sell", "who": "actor/clerk", "does": "sells", "reads": ["term/gadget#facts/price"]}],
}


def shop(*, answered=None):
    snapshot = Snapshot()
    snapshot.add(Record({"kind": "pain", "id": "slip", "area": "shop"}))
    snapshot.add(Record({"kind": "actor", "id": "clerk", "area": "shop", "nature": "human"}))
    gadget: dict[str, Value] = {"kind": "term", "id": "gadget", "area": "shop", "says": "a gadget", "because": ["decision/adopt-gadget"]}
    snapshot.add(Record({**gadget, "facts": {"price": {"says": "its price", "source": "actor/clerk"}}}))
    ask: dict[str, Value] = {"kind": "decision", "id": "adopt-gadget", "area": "shop", "because": ["pain/slip"], "options": OPTIONS}
    snapshot.add(Record({**ask, "proposal": {"chose": "yes", "why": "w", "heard": "h"}}))
    if answered:
        record_answer(snapshot, "decision/adopt-gadget", answered)
    return snapshot


def create(snapshot: Snapshot, address: str, fields: Value):
    batch: Value = {"members": [{"address": address, "create": fields}], "inspection": {"absent": [address]}}
    return preview_batch(snapshot, batch, preview_only=True)


def refused(result):
    return [finding for finding in result.findings if finding.variant == Rule.PROPOSED_WORD_USE]


def test_use_of_a_proposed_word_is_refused_naming_the_word_and_the_decision():
    [finding] = refused(create(shop(), "flow/sell", FLOW))
    assert finding.subject == "flow/sell"
    assert "term/gadget" in finding.text
    assert "decision/adopt-gadget" in finding.text


def test_use_after_the_owner_answers_is_allowed():
    for chose in ("yes", "no"):
        assert not refused(create(shop(answered=chose), "flow/sell", FLOW))


def test_a_proposal_citing_a_proposal_is_allowed():
    proposed: Value = {**FLOW, "because": ["decision/adopt-gadget"]}
    assert not refused(create(shop(), "flow/sell", proposed))
    asks: Value = {"kind": "decision", "area": "shop", "because": ["pain/slip"], "applies_to": ["term/gadget"], "options": OPTIONS}
    assert not refused(create(shop(), "decision/rename-gadget", asks))


def test_a_use_left_as_it_was_is_not_refused_again():
    snapshot = shop()
    snapshot.add(Record({**FLOW, "id": "sell"}))
    seen = fingerprint(record_data(snapshot.entries["flow/sell"]))
    batch: Value = {
        "members": [{"address": "flow/sell", "patch": {"says": "sell one"}}],
        "inspection": {"targets": [{"address": "flow/sell", "seen": seen}]},
    }
    assert not refused(preview_batch(snapshot, batch, preview_only=True))


def test_check_hints_at_the_use_and_clears_it_when_answered():
    for answered, expected in ((None, ["flow/sell"]), ("yes", [])):
        snapshot = shop(answered=answered)
        snapshot.add(Record({**FLOW, "id": "sell"}))
        found = [finding for finding in check(snapshot) if finding.variant == Rule.PROPOSED_WORD_IN_USE]
        assert [finding.subject for finding in found] == expected
        assert all(finding.hint for finding in found)
