"""One reach function (decisions software/ontology/decision/readers-are-rechecked, answered recheck-nearest-readers, and
satisfier-reaches-its-rule, answered holder-changed-rule-rechecked): the build hash, the readers of an entry, what a change marks,
`ogy impact`, the brief, `--via` and what a recheck waits for are all made from the kind files' `input` lines by `ogy.reach`, so
they cannot disagree. The property tests below fail when a second walk drifts from the hash."""

from dataclasses import replace
from pathlib import Path

import pytest
from pydantic import ValidationError
from tests.v1_fixtures import python

from ogy import built
from ogy.kindinput import Picked
from ogy.kinds import LINKING
from ogy.marks import reach, readers
from ogy.reach import How, passes
from ogy.receipts import work_left
from ogy.snapshot import Snapshot, load
from ogy.source import WorktreeSource
lazy from ogy.model import Address

HERE = Path(__file__).parent
ROOTS = [HERE / "fixtures" / "tool-library", HERE.parent / "examples" / "pet-shop", HERE.parent / "examples" / "task-loop"]


def read(root: Path) -> Snapshot:
    return load(WorktreeSource(root, "docs/kb"), python())


def edited(snapshot: Snapshot, address: Address, **fields: object) -> Snapshot:
    entry = snapshot.entries[address]
    return Snapshot(snapshot.ontology, {**snapshot.entries, address: replace(entry, fields={**entry.fields, **fields})}, [])


def _items(snapshot: Snapshot, address: Address) -> list[object]:
    value = snapshot.entries[address].fields["satisfies"]
    return list(value) if isinstance(value, list) else []


def line_of(snapshot: Snapshot, address: Address) -> built.Line:
    parts = snapshot.parts(address)
    return built.Line(parts.own, parts.inputs, dict.fromkeys(parts.proofs, "r"))


@pytest.mark.parametrize("root", ROOTS, ids=lambda root: root.name)
def test_every_entry_that_reads_a_changed_entry_through_the_hash_is_marked_by_reach(root: Path) -> None:
    """Soundness against the build hash: whatever moves in a reader's inputs when an entry's sentence changes is in what reach marks."""
    before = read(root)
    for address in sorted(before.entries, key=str):
        sentence = before.kind_of(address).sentence
        if not sentence or not isinstance(before.entries[address].fields.get(sentence), str):
            continue
        after = edited(before, address, **{sentence: "Said another way, so that it means something else."})
        moved = {at for at in after.entries if at != address and after.parts(at).inputs != before.parts(at).inputs}
        assert moved <= reach(before, address).marked, (address, sorted(moved - reach(before, address).marked))


@pytest.mark.parametrize("root", ROOTS, ids=lambda root: root.name)
def test_every_entry_whose_inputs_move_when_a_link_field_is_cleared_is_marked_by_reach(root: Path) -> None:
    """Soundness for links, as the sentence test is for text: clear each set link field of each entry; whatever moves in a reader's
    inputs is marked by reach, from the entry as it was (the old target) or as it is after (a new target)."""
    before, checked = read(root), 0
    for address in sorted(before.entries, key=str):
        for name, spec in before.kind_of(address).fields.items():
            if spec.type not in LINKING or not before.entries[address].fields.get(name):
                continue
            after = edited(before, address, **{name: None})
            moved = {at for at in after.entries if at != address and after.parts(at).inputs != before.parts(at).inputs}
            marked = reach(before, address, fields=[name]).marked | reach(after, address, fields=[name]).marked
            assert moved <= marked, (address, name, sorted(moved - marked))
            checked += len(moved)
    assert checked  # not vacuous


@pytest.mark.parametrize("root", ROOTS, ids=lambda root: root.name)
def test_a_change_goes_on_only_through_a_carried_reader(root: Path) -> None:
    """Nearest readers, not readers of readers: every mark is read from the changed entry or from a carried one."""
    snapshot = read(root)
    for address in sorted(snapshot.entries, key=str):
        for item in reach(snapshot, address).rechecks:
            assert item.via == address or passes(snapshot.kind_of(item.via)), (address, item)
            assert item.carried == passes(snapshot.kind_of(item.address))


@pytest.mark.parametrize("root", ROOTS, ids=lambda root: root.name)
def test_a_reader_that_reads_only_the_address_is_not_marked_by_a_change_of_content(root: Path) -> None:
    """Only the readers of content and of picked fields are marked; one that reads only the address (a served step's choices, a holder
    of a rule) moves when the set of what it reads moves, which is a change of its own or of the readers' links."""
    snapshot = read(root)
    for address in sorted(snapshot.entries, key=str):
        found = {item.address for item in readers(snapshot, address)}
        only_address = {at for at in found if all(item.how is How.ADDRESS for item in readers(snapshot, address) if item.address == at)}
        near = {item.address for item in reach(snapshot, address, fields=()).rechecks if item.via == address}
        assert not only_address & near, (address, sorted(only_address & near))


def test_a_retargeted_satisfies_is_a_change_of_the_holder_and_a_recheck_of_the_old_and_the_new_rule() -> None:
    before = read(ROOTS[0])
    holders = {
        at: [target for item in _items(before, at) if (target := before.resolve(str(item))) is not None]
        for at in sorted(before.entries, key=str)
        if before.entries[at].fields.get("satisfies") and before.kind_of(at).fields.get("satisfies")
    }
    holder, old = next((at, targets[0]) for at, targets in holders.items() if targets and before.kind_of(targets[0]).kind == "rule")
    new = next(at for at in sorted(before.entries, key=str) if at.kind == "rule" and at != old and at not in holders[holder])
    after = edited(before, holder, satisfies=[str(new)])
    assert built.owns(built.moved(line_of(before, holder), after.parts(holder)))  # the holder: a hand item
    for rule in (old, new):  # the rule reads who holds it: a recheck, never a change of its own
        names = built.moved(line_of(before, rule), after.parts(rule))
        assert names == [f"input.<-satisfies {holder}"] and not built.owns(names), (rule, names)


def test_a_rule_reads_the_addresses_of_what_satisfies_it_and_the_pin_of_a_dependency() -> None:
    snapshot = read(ROOTS[0])
    rule = next(at for at in sorted(snapshot.entries, key=str) if at.kind == "rule" and snapshot.links.backward(at, "satisfies"))
    kind = snapshot.kind_of(rule)
    assert kind.input_from["satisfies"].address and kind.input_from["satisfies"].fields == ("pin",)
    holder = next(iter(sorted(snapshot.links.backward(rule, "satisfies"))))
    assert any(item.address == rule and item.how is How.ADDRESS for item in readers(snapshot, holder))


def test_a_picked_input_reads_fields_parts_or_addresses_never_a_mix_of_fields_and_parts() -> None:
    assert Picked(address=True).address and Picked(fields=("pin",), address=True).fields == ("pin",)
    for bad in ({}, {"fields": ["a"], "parts": ["b"]}, {"parts": ["b"], "address": True}):
        with pytest.raises(ValidationError):
            Picked.model_validate(bad)


@pytest.mark.parametrize("root", ROOTS, ids=lambda root: root.name)
def test_every_tracked_entry_has_a_line_or_a_work_item(root: Path) -> None:
    """The class guard of a silent skip: an entry that is tracked (a test, a place, a carried or a reason kind) and has no built line is
    work (`unbuilt`), so an edit to it is never invisible to `ogy work`, `check` and `stamp`."""
    snapshot, source = read(root), WorktreeSource(root, "docs/kb")
    tracked = {str(at) for at in snapshot.entries if snapshot.tracked(at)}
    record = {str(at): line_of(snapshot, at) for at in sorted(snapshot.entries) if snapshot.tracked(at)}
    del record[min(record)]  # every line but the first
    owed = {item.address for item in work_left(snapshot, record, source.repo_file) if str(item.status) == "unbuilt"}
    assert tracked - set(record) <= owed
    assert tracked <= {item.address for item in work_left(snapshot, {}, source.repo_file)} | set(record)
