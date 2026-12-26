"""Pure record work runs once across projections and expires with each check (ogy-i6bl)."""

from collections import Counter
from copy import deepcopy
from typing import TYPE_CHECKING

import pytest
from tests.check.test_v3_check_scaling import grown_shop, listed, store

from ogy.check import data, reasons
from ogy.check.checks import check
from ogy.effective import links
from ogy.entries import reference_walk
from ogy.entries.model import Record
from ogy.storage.snapshot import Snapshot

if TYPE_CHECKING:
    from collections.abc import Iterator

    from ogy.entries.model import Value
    from ogy.entries.reference_walk import Link


def test_check_reuses_validation_and_walks_for_unchanged_records(monkeypatch: pytest.MonkeyPatch) -> None:
    snapshot = grown_shop(5)
    original = {id(entry): entry for entry in snapshot.entries.values()}
    serialized: Counter[int] = Counter()
    validated: Counter[int] = Counter()
    traversed: Counter[tuple[str, str, str, str]] = Counter()
    encoded: dict[int, tuple[dict[str, Value], int]] = {}
    record_data, validate_entry, walk = links.record_data, links.validate_entry, reference_walk.walk

    def counted_data(record: Record) -> dict[str, Value]:
        result = record_data(record)
        if id(record) in original:
            serialized[id(record)] += 1
            encoded[id(result)] = result, id(record)
        return result

    def counted_validate(value: Value, address: str = "") -> Record:
        if id(value) in encoded:
            validated[encoded[id(value)][1]] += 1
        return validate_entry(value, address)

    def counted_walk(
        record: Record,
        shape: str,
        owner: str,
        subject: str,
        *,
        historical: bool = False,
        path: str = "",
        occurrence: tuple[str | int, ...] = (),
    ) -> Iterator[tuple[str, Link]]:
        if (shape == "flow" and not path) or (shape == "Option" and path.startswith("options/")):
            traversed[shape, owner, subject, path] += 1
        return walk(record, shape, owner, subject, historical=historical, path=path, occurrence=occurrence)

    monkeypatch.setattr(links, "record_data", counted_data)
    monkeypatch.setattr(links, "validate_entry", counted_validate)
    for module in (links, data, reasons, reference_walk):
        if hasattr(module, "walk"):
            monkeypatch.setattr(module, "walk", counted_walk)
    check(snapshot)
    assert serialized and validated and traversed
    assert max(serialized.values()) == 1, serialized
    assert max(validated.values()) == 1, validated
    assert max(traversed.values()) == 1, traversed


def test_check_discards_its_memo_and_sees_in_place_edits(monkeypatch: pytest.MonkeyPatch) -> None:
    snapshot = grown_shop(2)
    snapshot.add(Record({"id": "extra", "kind": "decision", "area": "shop"}))
    decision = snapshot.entries["decision/hold-policy"]
    options = listed(decision, "options")
    options[0]["delegates"] = {"targets": ["decision/extra"], "when": {"text": "Small."}}
    store(decision, "options", options)
    retained: list[Snapshot] = []
    derive = Snapshot.derive

    def keep(self: Snapshot, entries: dict[str, Record], touched: list[str], **changes: object) -> Snapshot:
        result = derive(self, entries, touched, **changes)
        retained.append(result)
        return result

    monkeypatch.setattr(Snapshot, "derive", keep)
    assert not any(finding.check == "C1" and "decision/extra" in finding.addresses for finding in check(snapshot))
    assert retained
    scope = retained[0].index_trust
    assert scope is not None and not scope.valid
    assert not scope.memo
    assert not deepcopy(scope).memo
    del snapshot.entries["decision/extra"]
    options = listed(decision, "options")
    options[0]["delegates"] = {"targets": ["decision/extra", "decision/absent"], "when": {"text": "Small."}}
    store(decision, "options", options)
    findings = check(snapshot)
    for target in ("decision/extra", "decision/absent"):
        assert any(finding.check == "C1" and target in finding.addresses for finding in findings)
    snapshot.entries["term/animal"].write("kind", "invalid")
    assert any(finding.subject == "term/animal" and finding.check == "R1" for finding in check(snapshot))


def test_reference_work_outside_a_live_check_is_computed_directly() -> None:
    snapshot = grown_shop(0)
    record = snapshot.entries["flow/launch"]
    with snapshot.trusted_index() as kept:
        assert links.walked(kept, record, "flow", record.address, record.address)
    for current in (snapshot, kept):
        record.write("because", ["pain/new"])
        assert any(link.target == "pain/new" for _, link in links.walked(current, record, "flow", record.address, record.address))
        record.write("because", ["pain/later"])
        assert any(link.target == "pain/later" for _, link in links.walked(current, record, "flow", record.address, record.address))


def test_reference_memo_distinguishes_all_traversal_arguments() -> None:
    snapshot = grown_shop(0)
    record = snapshot.entries["decision/hold-policy"]
    with snapshot.trusted_index() as indexed:
        for shape, owner, subject, path, occurrence, body, child in (
            ("decision", record.address, record.address, "", (), False, ""),
            ("decision", "decision/other", record.address, "", (), False, ""),
            ("decision", record.address, "different", "", (), False, ""),
            ("decision", record.address, record.address, "prefix.", (), False, ""),
            ("decision", record.address, record.address, "", ("prefix",), False, ""),
            ("decision", record.address, record.address, "", (), True, ""),
            ("Option", record.address, record.address, "", (), False, ""),
            ("Grant", record.address, record.address, "", (), False, "delegates"),
        ):
            active = record.child(child) if child else record
            active = Record(active.data) if body else active
            expected = list(reference_walk.walk(active, shape, owner, subject, path=path, occurrence=occurrence))
            for _ in range(2):
                assert (
                    links.walked(indexed, record, shape, owner, subject, path=path, occurrence=occurrence, body=body, child=child)
                    == expected
                )


def test_failed_check_scope_discards_work_and_deep_copies_expire() -> None:
    snapshot = grown_shop(0)
    with pytest.raises(RuntimeError, match="interrupted"), snapshot.trusted_index() as indexed:
        record = indexed.entries["flow/launch"]
        links.walked(indexed, record, "flow", record.address, record.address)
        scope = indexed.index_trust
        assert scope is not None and scope.memo
        detached = deepcopy(scope)
        assert not detached.valid and not detached.memo
        message = "interrupted"
        raise RuntimeError(message)
    assert not scope.valid and not scope.memo
