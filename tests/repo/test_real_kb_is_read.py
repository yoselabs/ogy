"""A check that reads files outside the entry root inspects some on the real base (ledger 108)."""

from pathlib import Path

from ogy.check.src_inspection import Sources, check_sources, entry_sources, work_tree
from ogy.entries.rules import Rule
from ogy.storage.snapshot import load

KB = Path(__file__).resolve().parents[2] / "docs" / "kb"


def test_source_check_finds_the_repository_and_resolves_citations_of_the_real_base():
    snapshot = load(KB)  # a plain `ogy check docs/kb`: no repository given, only the storage root
    assert snapshot.repository is None
    repository = work_tree(snapshot.storage_root)
    assert repository is not None, "the check would find no work tree and pass silently"
    sources = Sources(snapshot, repository)
    locations = [place for entry in snapshot.entries.values() for place in entry_sources(entry)]
    assert len(locations) > 50, "the real base cites too few places for the check to mean anything"
    assert sum(1 for place in locations if sources.resolve(place) == "") > 10
    assert [finding for finding in check_sources(snapshot) if finding.variant is Rule.SOURCE_LOCATION] == []
