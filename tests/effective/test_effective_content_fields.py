"""`effective_content` of a decision keeps every field of the kind but the two it replaces (ledger 100)."""

from typing import TYPE_CHECKING

from ogy.effective.assignments import effective_content
from ogy.entries.model import Record, parse_fields
from ogy.entries.schema import fields_of
from ogy.storage.snapshot import Snapshot

if TYPE_CHECKING:
    from ogy.entries.values import Value

REPLACED = {"options", "proposal"}


def test_an_effective_decision_drops_only_options_and_proposal():
    data: dict[str, Value] = {name: _sample(name) for name in fields_of("decision")}
    entry = Record(parse_fields(data, "decision"))
    snapshot = Snapshot(entries={"decision/d": entry}, subjects={"decision/d": entry})
    content = effective_content(snapshot, "decision/d")
    assert isinstance(content, dict)
    assert set(content) - {"effective"} == set(fields_of("decision")) - REPLACED


LISTS = {"options": [], "src": [], "verify": [], "applies_to": [], "uses": [], "because": []}


def _sample(name):
    if name == "proposal":
        return {}
    return LISTS.get(name, "decision" if name == "kind" else "x")
