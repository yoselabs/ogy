"""Count shared option, reservation and source work across hypothetical checks."""

from collections import Counter
from typing import TYPE_CHECKING

from tests.check.test_v3_check_scaling import grown_shop, listed, store
from tests.v3_records import edit_options, patch_record
lazy import pytest

from ogy.check.checks import check
from ogy.effective import assignments, candidates
from ogy.effective.candidates import option_snapshot
from ogy.entries import qualified_ids
from ogy.entries.model import EffectiveAnswer, Record
from ogy.entries.records import thaw_value
lazy from ogy.storage.snapshot import Snapshot

if TYPE_CHECKING:
    from collections.abc import Iterator

    from ogy.effective.candidates import OptionProjection
    from ogy.entries.model import Value
    from ogy.events.history import History


def test_options_build_once_per_record_per_check(monkeypatch: pytest.MonkeyPatch) -> None:
    snapshot = grown_shop(8)
    decision = snapshot.entries["decision/hold-policy"]
    options = listed(decision, "options")
    options.extend({**options[0], "id": f"alternative-{n}"} for n in range(30))
    store(decision, "options", options)
    originals = {id(entry) for entry in snapshot.entries.values()}
    built: Counter[int] = Counter()
    build = Record.build_options

    def counted(self: Record) -> tuple[Record, ...]:
        if id(self) in originals:
            built[id(self)] += 1
        return build(self)

    monkeypatch.setattr(Record, "build_options", counted)
    for expected in (1, 2):
        check(snapshot)
        assert built[id(decision)] == expected
        assert max(built.values()) == expected


def test_options_see_shared_alias_edits_between_checks() -> None:
    snapshot = grown_shop(0)
    decision = snapshot.entries["decision/hold-policy"]
    option = edit_options(decision)[0]
    check(snapshot)
    patch_record(option).child("parameter/hold").write("value", 19)
    with snapshot.trusted_index():
        effects = thaw_value(decision.options()[0].sets())
        assert isinstance(effects, dict)
        patch = effects["parameter/hold"]
        assert isinstance(patch, dict)
        assert patch["value"] == 19
    for mutate in (
        lambda: decision.write("options", [{"id": "written"}]),
        lambda: decision.write("options", [{"id": "fields"}]),
        lambda: decision.drop("options"),
    ):
        before = decision.options()
        mutate()
        with snapshot.trusted_index():
            assert decision.options() != before


def test_reused_parts_skips_serialization_without_reservations(monkeypatch: pytest.MonkeyPatch) -> None:
    snapshot = grown_shop(5)
    serialized: list[Record] = []
    encode = qualified_ids.record_data

    def counted(record: Record) -> dict[str, Value]:
        serialized.append(record)
        return encode(record)

    monkeypatch.setattr(qualified_ids, "record_data", counted)
    check(snapshot)
    assert not serialized


def test_reused_parts_serializes_unchanged_entries_once_per_check(monkeypatch: pytest.MonkeyPatch) -> None:
    snapshot = grown_shop(5)
    snapshot.reserved_parts = frozenset({("term/animal#facts", "contact")})
    originals = {id(entry) for entry in snapshot.entries.values()}
    serialized: Counter[int] = Counter()
    built: Counter[int] = Counter()
    retained: list[qualified_ids.PartSnapshot] = []
    encode = qualified_ids.record_data
    build = qualified_ids.build_reused_part_keys

    def counted(record: Record) -> dict[str, Value]:
        if id(record) in originals:
            serialized[id(record)] += 1
        return encode(record)

    def counted_build(current: qualified_ids.PartSnapshot) -> list[qualified_ids.PartKey]:
        retained.append(current)
        built[id(current)] += 1
        return build(current)

    monkeypatch.setattr(qualified_ids, "record_data", counted)
    monkeypatch.setattr(qualified_ids, "build_reused_part_keys", counted_build)
    for expected in (1, 2):
        check(snapshot)
        assert set(serialized) == originals
        assert set(serialized.values()) == {expected}
        assert len(built) > 10
        assert set(built.values()) == {1}


def test_projection_sources_enumerated_once_per_snapshot(monkeypatch: pytest.MonkeyPatch) -> None:
    snapshot = grown_shop(5)
    builds: Counter[int] = Counter()
    entries: Counter[int] = Counter()
    retained: list[Snapshot] = []
    build, entry_sources = assignments.build_projection_sources, assignments.entry_sources
    originals = {id(entry) for entry in snapshot.entries.values()}

    def counted(current: Snapshot) -> Iterator[OptionProjection]:
        retained.append(current)
        builds[id(current)] += 1
        return build(current)

    def counted_entry(owner: str, entry: Record, parents: list[OptionProjection]) -> tuple[OptionProjection, ...]:
        if id(entry) in originals:
            entries[id(entry)] += 1
        return entry_sources(owner, entry, parents)

    monkeypatch.setattr(assignments, "build_projection_sources", counted)
    monkeypatch.setattr(assignments, "entry_sources", counted_entry)
    check(snapshot)
    assert len(builds) > 10
    assert set(builds.values()) == {1}
    assert entries and set(entries.values()) == {1}


def test_derived_sources_preserve_order_and_refresh_touched_decisions() -> None:
    snapshot = grown_shop(2)
    decision = snapshot.entries["decision/policy-0"]
    patch = Record({"sets": {decision.address: {"options": [{"id": "new", "sets": {}}]}}})
    with snapshot.trusted_index() as indexed:
        before = list(assignments.projection_sources(indexed))
        derived = option_snapshot(indexed, patch)
        after = list(assignments.projection_sources(derived))
        assert after == list(assignments.projection_sources(derived))
        assert [item.choice for item in after] == [
            choice
            for owner in indexed.entries
            for choice in ([(owner, "new")] if owner == decision.address else [item.choice for item in before if item.owner == owner])
        ]
        assert all(item is next(old for old in before if old.key == item.key) for item in after if item.owner != decision.address)


def test_sources_refresh_reviewed_flags_when_answers_change() -> None:
    snapshot = grown_shop(2)
    decision = snapshot.entries["decision/policy-0"]
    option = decision.options()[0]
    answer = EffectiveAnswer("reviewed", decision.address, option)
    with snapshot.trusted_index() as indexed:
        before = list(assignments.projection_sources(indexed))
        reviewed = indexed.derive(dict(indexed.entries), [], answers=(answer,))
        sources = list(assignments.projection_sources(reviewed))
        matched = next(item for item in sources if item.choice == (decision.address, option.text("id")))
        assert matched.reviewed
        assert sources[-1].answer == "reviewed"
        assert all(item is old for item, old in zip(sources[:-1], before, strict=True) if item.owner != decision.address)
        other = EffectiveAnswer("reviewed", decision.address, option.patched(Record({"sets": {"parameter/hold-0": {"value": 9}}})))
        changed = reviewed.derive(dict(reviewed.entries), [], answers=(other,))
        assert not next(item for item in assignments.projection_sources(changed) if item.key == matched.key).reviewed


def test_reviewed_history_decodes_once_per_snapshot_per_check(monkeypatch: pytest.MonkeyPatch) -> None:
    snapshot = grown_shop(5)
    snapshot.answers = None
    decoded: Counter[int] = Counter()
    decode = candidates.history_answers

    def counted(history: History, entries: dict[str, Record]) -> tuple[EffectiveAnswer, ...]:
        decoded[id(entries)] += 1
        return decode(history, entries)

    monkeypatch.setattr(candidates, "history_answers", counted)
    check(snapshot)
    assert decoded
    assert set(decoded.values()) == {1}
