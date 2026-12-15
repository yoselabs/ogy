"""ogy-e9kc: the v3 check of a base with many proposals does work linear in its options, not options times entries.

The converted own knowledge base (651 entries, 504 decisions, 1321 options, 137 projected states) did not finish in ten minutes:
every option of every checked state rebuilt the whole snapshot, every state was checked twice, and each entry was compared with every
other for identity clashes. The bounds count work instead of reading a clock, so a loaded machine cannot fail them; the one clock
bound is about four times the measured time.
"""

import time
from pathlib import Path

from tests.v3_records import load_fixture

from ogy.v3 import checks
from ogy.v3.checks import check
from ogy.v3.model import Record
from ogy.v3.records import record_data
from ogy.v3.snapshot import Snapshot

SHOP = Path("tests/fixtures/v3/pet-shop")
PAIRS = 60


def grown_shop(pairs: int) -> Snapshot:
    """The pet shop plus `pairs` decisions, each proposing a hold that differs from its parameter's stored value."""
    snapshot = load_fixture(SHOP)
    for number in range(pairs):
        address = f"hold-{number}"
        snapshot.add(
            Record(
                {
                    "id": f"policy-{number}",
                    "kind": "decision",
                    "area": "shop",
                    "says": "How long should the shop hold an animal?",
                    "because": ["pain/abandoned-reservations"],
                    "applies_to": ["flow/launch"],
                    "uses": [f"parameter/{address}"],
                    "options": [
                        {"id": "short", "label": "Three days.", "sets": {f"parameter/{address}": {"value": 3, "unit": "calendar days"}}},
                        {"id": "long", "label": "Five days.", "sets": {f"parameter/{address}": {"value": 5, "unit": "calendar days"}}},
                    ],
                    "proposal": {"chose": "short", "why": "Release abandoned holds sooner."},
                }
            )
        )
        snapshot.add(
            Record(
                {
                    "id": address,
                    "kind": "parameter",
                    "area": "shop",
                    "says": "Reservation duration.",
                    "because": [f"decision/policy-{number}"],
                    "value": 4,
                    "unit": "calendar days",
                }
            )
        )
    return snapshot


def test_check_adds_and_checks_each_projected_state_once(monkeypatch):
    """Entries are added only where an option changes one, and each distinct state is checked once, however large the base."""
    snapshot = grown_shop(PAIRS)
    entries = len(snapshot.entries)
    options = sum(len(entry.options()) for entry in snapshot.entries.values())
    added, checked = [], []
    add, plain_check = Snapshot.add, checks.plain_check
    monkeypatch.setattr(Snapshot, "add", lambda self, *args, **kwargs: (added.append(1), add(self, *args, **kwargs))[1])
    monkeypatch.setattr(checks, "plain_check", lambda *args, **kwargs: (checked.append(1), plain_check(*args, **kwargs))[1])
    findings = check(snapshot)
    assert not [finding for finding in findings if finding.check in {"R1", "R2", "R3"}]  # a well-formed base, so projections ran on it
    # One check of the base itself and one of each projected state (each option here changes its parameter): twice that when a
    # state is checked again as the baseline of its own projections, and none when projection is skipped.
    assert options <= len(checked) <= options + 10
    # Every option of every checked state is projected, and a projection adds the entries its effects touch: a few per option,
    # where rebuilding the snapshot added every entry (here about options * states * entries).
    assert len(added) <= 3 * options * len(checked)
    assert entries > 2 * PAIRS


def test_check_of_a_grown_base_stays_within_four_times_its_measured_time():
    """The clock bound: about two and a half seconds of processor time measured; a loaded or a slower machine still passes."""
    snapshot = grown_shop(PAIRS)
    started = time.process_time()
    check(snapshot)
    assert time.process_time() - started < 10


def test_check_sees_a_reference_broken_by_editing_a_record_in_place():
    """Records are mutable: an option that defers to a fact the term has since dropped is found, as when every option was rebuilt."""
    snapshot = load_fixture(SHOP)
    snapshot.add(Record({"id": "item", "kind": "term", "area": "shop", "says": "An item.", "facts": {"old": {"says": "Its old fact."}}}))
    options = record_data(snapshot.entries["decision/hold-policy"])["options"]
    options[0]["defers"] = ["term/item#facts/old"]
    snapshot.entries["decision/hold-policy"].write("options", options)
    snapshot.entries["term/item"].drop("facts")
    assert any(
        finding.check == "C1" and finding.subject == "decision/hold-policy#options/short" and "term/item#facts/old" in finding.addresses
        for finding in check(snapshot)
    )
