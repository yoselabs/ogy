"""A build hash never depends on the order the entries are asked in: a hash computed across a cycle cut is not memoised."""

from pathlib import Path

import pytest
from tests.conftest import python

from ogy.paths import inputs
from ogy.snapshot import Snapshot, load
from ogy.source import WorktreeSource

HERE = Path(__file__).parent
ROOTS = [HERE / "fixtures" / "tool-library", HERE.parent / "examples" / "pet-shop", HERE.parent / "examples" / "task-loop"]


def read(root: Path) -> Snapshot:
    return load(WorktreeSource(root, "docs/kb"), python())


@pytest.mark.parametrize("root", ROOTS, ids=lambda root: root.name)
def test_an_entry_asked_alone_has_the_hash_it_has_in_a_full_pass(root: Path) -> None:
    full = read(root)
    in_pass = {address: full.build_hash(address) for address in sorted(full.entries, key=str)}
    for address, expected in in_pass.items():
        assert read(root).build_hash(address) == expected, address
    backwards = read(root)
    assert {address: backwards.build_hash(address) for address in sorted(in_pass, key=str, reverse=True)} == in_pass


def test_a_list_part_link_is_not_yet_in_its_rows_hash() -> None:
    """Gap pinned for C2: an effect is a list part of its row, so its `on` input is declared but no input path of the row reads
    it; when C2 reads list parts' links into the row's hash, this test changes with it."""
    ontology = python()
    assert ontology.kinds["effect"].fields["on"].input is not None
    for name in ("case", "choice", "timeout"):
        paths = inputs(ontology, ontology.kinds[name])
        assert not any("effect" in hop or "on" in hop.split() for path in paths for hop in path), name
