"""A build hash never depends on the order the entries are asked in: a hash computed across a cycle cut is not memoised."""

from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest
from tests.v1_fixtures import line_for, python

from ogy import built
from ogy.kinds import Holds
from ogy.paths import CONTENT, inputs
from ogy.snapshot import Snapshot, load
from ogy.source import WorktreeSource
lazy from ogy.model import Address

HERE = Path(__file__).parent
pytestmark = pytest.mark.usefixtures("cached_yaml")
ROOTS = [HERE / "fixtures" / "tool-library", HERE.parent / "examples" / "pet-shop", HERE.parent / "examples" / "task-loop"]


def read(root: Path) -> Snapshot:
    return load(WorktreeSource(root, "docs/kb"), python())


@pytest.mark.parametrize("root", ROOTS, ids=lambda root: root.name)
def test_an_entry_asked_alone_has_the_hash_it_has_in_a_full_pass(root: Path) -> None:
    pristine = read(root)
    full = deepcopy(pristine)
    in_pass = {address: full.build_hash(address) for address in sorted(full.entries, key=str)}
    for address, expected in in_pass.items():
        # Copy before any hashing: entry mutations and ontology caches cannot cross passes.
        alone = deepcopy(pristine)
        assert alone.build_hash(address) == expected, address
    backwards = deepcopy(pristine)
    assert {address: backwards.build_hash(address) for address in sorted(in_pass, key=str, reverse=True)} == in_pass


def test_a_list_part_link_is_in_its_rows_hash() -> None:
    """An effect is a list part of its row: the `on` input it declares is an input of the row that holds it."""
    ontology = python()
    assert ontology.kinds["effect"].fields["on"].input is not None
    for name in ("case", "choice", "timeout"):
        assert ("on", CONTENT) in inputs(ontology, ontology.kinds[name]), name


def _edited(snapshot: Snapshot, address: Address, **fields: object) -> Snapshot:
    entry = snapshot.entries[address]
    return Snapshot(snapshot.ontology, {**snapshot.entries, address: replace(entry, fields={**entry.fields, **fields})}, [])


def test_a_changed_target_of_a_list_part_link_moves_the_input_of_its_row_alone() -> None:
    before = read(HERE / "fixtures" / "tool-library")
    rows = {
        row: [
            target
            for effect in cast("list[dict[str, object]]", before.entries[row].fields["effects"])
            if (target := before.resolve(str(effect["on"]))) is not None
        ]
        for row in sorted(before.entries, key=str)
        if row.kind in ("case", "choice", "timeout") and before.entries[row].fields.get("effects")
    }
    row, target = next((row, targets[0]) for row, targets in rows.items() if targets and targets[0].kind == "entity")
    after = _edited(before, target, says="Changed so that it means something else.")
    moved = built.moved(line_for(before, row), after.parts(row))
    assert moved == [f"input.on {target}"]


def test_every_field_and_input_of_an_entry_is_in_its_parts() -> None:
    """Whatever moves the build hash moves a named part: the hash is the hash of the parts."""
    before = read(HERE / "fixtures" / "tool-library")
    loan = next(a for a in before.entries if str(a).endswith("/entity/loan"))
    after = _edited(before, loan, says="Changed.")
    assert before.build_hash(loan) != after.build_hash(loan)
    assert built.moved(line_for(before, loan), after.parts(loan)) == ["own.says"]


@pytest.mark.parametrize("root", ROOTS, ids=lambda root: root.name)
def test_no_part_field_shares_a_name_with_a_field_of_the_kind_that_holds_it(root: Path) -> None:
    """A list part's link field is read by the row under its own name: a clash would read two fields as one."""
    ontology = read(root).ontology
    for name, kind in ontology.kinds.items():
        for part in (part for part in ontology.parts_of(name) if part.holding is Holds.LIST):
            assert not set(part.fields) & set(ontology.specs(kind)), (name, part.kind)
