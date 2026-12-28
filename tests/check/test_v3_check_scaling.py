import time
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, cast

import pytest
from tests.v3_records import load_fixture

from ogy.check import checks
from ogy.check.checks import check
from ogy.effective.candidates import option_snapshot
from ogy.entries.model import Record
from ogy.entries.records import record_data
from ogy.storage.snapshot import Snapshot

if TYPE_CHECKING:
    from ogy.entries.values import Value

SHOP = Path("tests/fixtures/v3/pet-shop/entries")
PAIRS = 60


def grown_shop(pairs: int) -> Snapshot:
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
    snapshot = grown_shop(PAIRS)
    entries = len(snapshot.entries)
    options = sum(len(entry.options()) for entry in snapshot.entries.values())
    added, checked = [], []
    add, plain_check = Snapshot.add, checks.plain_check
    monkeypatch.setattr(Snapshot, "add", lambda self, *args, **kwargs: (added.append(1), add(self, *args, **kwargs))[1])
    monkeypatch.setattr(checks, "plain_check", lambda *args, **kwargs: (checked.append(1), plain_check(*args, **kwargs))[1])
    findings = check(snapshot)
    assert not [finding for finding in findings if finding.check in {"R1", "R2", "R3"}]
    assert options <= len(checked) <= options + 10
    assert len(added) <= 3 * options * len(checked)
    assert entries > 2 * PAIRS


def test_check_of_a_grown_base_stays_within_four_times_its_measured_time():
    snapshot = grown_shop(PAIRS)
    started = time.process_time()
    check(snapshot)
    assert time.process_time() - started < 10


def test_check_sees_a_reference_broken_by_editing_a_record_in_place():
    snapshot = load_fixture(SHOP)
    snapshot.add(Record({"id": "extra", "kind": "decision", "area": "shop"}))
    options = listed(snapshot.entries["decision/hold-policy"], "options")
    options[0]["delegates"] = {"targets": ["decision/extra"], "when": {"text": "Small."}}
    store(snapshot.entries["decision/hold-policy"], "options", options)
    del snapshot.entries["decision/extra"]
    assert any(
        finding.check == "C1" and finding.subject == "decision/hold-policy#options/short" and "decision/extra" in finding.addresses
        for finding in check(snapshot)
    )


def listed(entry: Record, key: str) -> list[dict[str, Value]]:
    return cast("dict[str, list[dict[str, Value]]]", record_data(entry))[key]


def store(entry: Record, key: str, items: list[dict[str, Value]]) -> None:
    entry.write(key, cast("list[Value]", items))


def edit_steps(snapshot: Snapshot, second: str) -> None:
    flow = snapshot.entries["flow/launch"]
    steps = listed(flow, "steps")
    steps[1]["id"] = second
    store(flow, "steps", steps)


def test_check_leaves_its_snapshot_whole_when_an_edit_gives_two_subjects_one_name():
    snapshot = load_fixture(SHOP)
    original = str(listed(snapshot.entries["flow/launch"], "steps")[1]["id"])
    entries, errors = dict(snapshot.entries), list(snapshot.errors)
    edit_steps(snapshot, str(listed(snapshot.entries["flow/launch"], "steps")[0]["id"]))
    assert check(snapshot)
    assert snapshot.entries == entries
    assert snapshot.errors == errors
    edit_steps(snapshot, original)
    assert not check(snapshot)


@pytest.mark.parametrize("case", ["grown", "empty target", "removal", "fact dropped", "shared subjects"])
def test_projecting_from_the_index_finds_what_rebuilding_every_option_finds(monkeypatch, case):
    snapshot = grown_shop(5) if case == "grown" else load_fixture(SHOP)
    options = listed(snapshot.entries["decision/hold-policy"], "options")
    if case == "empty target":
        options[0]["sets"] = {"": {"says": "New detail"}}
    elif case == "shared subjects":
        options[0]["sets"] = {
            "term/animal#facts/a": {},
            "term/animal": {"facts": {"a": {}, "b": {}}},
            "term/animal#facts/b": {},
        }
    elif case == "removal":
        options[0]["sets"] = {"parameter/hold": None}
    elif case == "fact dropped":
        options[0]["sets"] = {"term/animal#facts/contact": {}}
        snapshot.entries["term/animal"].drop("facts")
    store(snapshot.entries["decision/hold-policy"], "options", options)
    incremental = [finding.identity for finding in check(snapshot)]
    monkeypatch.setattr(
        Snapshot, "derive", lambda self, entries, touched, **changes: replace(self, entries=entries, subjects={}, **changes)
    )
    assert incremental == [finding.identity for finding in check(snapshot)]


def test_a_projection_kept_after_the_check_is_no_longer_trusted():
    snapshot = load_fixture(SHOP)
    option = snapshot.entries["decision/hold-policy"].options()[0]
    with snapshot.trusted_index() as indexed:
        kept = option_snapshot(indexed, option)
    snapshot.entries["term/animal"].drop("facts")
    assert "term/animal#facts/contact" not in option_snapshot(kept, option).subjects


def test_a_deep_copy_of_a_projection_is_not_trusted():
    snapshot = load_fixture(SHOP)
    option = snapshot.entries["decision/hold-policy"].options()[0]
    with snapshot.trusted_index() as indexed:
        kept = deepcopy(option_snapshot(indexed, option))
    kept.entries["term/animal"].drop("facts")
    assert "term/animal#facts/contact" not in option_snapshot(kept, option).subjects
