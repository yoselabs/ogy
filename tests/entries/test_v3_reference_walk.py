"""Every schema reference declaration has a concrete traversal witness."""

import pytest

from ogy.entries.model import Record, reference_form, validate
from ogy.entries.reference_walk import walk
from ogy.entries.schema import COMMON, KINDS, SHAPES, Reference
lazy from ogy.entries.values import Value

WITNESSES: dict[str, dict[str, Value]] = {
    "decision": {"applies_to": ["flow/work"], "uses": ["parameter/delay"]},
    "Fact": {"source": "actor/owner", "reads": ["term/item#facts/base"]},
    "Option": {
        "id": "keep",
        "sets": {
            "flow/work": {
                "steps": [
                    {
                        "id": "wait",
                        "reads": ["term/item#facts/base"],
                        "writes": ["term/item#facts/result"],
                        "outcomes": [{"id": "done", "after": "parameter/delay"}],
                    }
                ]
            }
        },
        "defers": ["flow/work"],
    },
    "Acceptance": {"call": "flow/work#steps/wait", "reviewed": {"id": "wait", "who": "actor/owner"}, "obligations": []},
    "Obligation": {
        "kind": "handling",
        "result": "flow/work#outcomes/wait/done",
        "reviewed": {"id": "done", "after": "parameter/delay"},
    },
    "Grant": {"targets": ["decision/policy", "area/shop"]},
    "Step": {
        "id": "wait",
        "who": "actor/owner",
        "to": "flow/worker",
        "uses": ["parameter/delay"],
        "reads": ["term/item#facts/base"],
        "writes": ["term/item#facts/result"],
    },
    "Outcome": {
        "id": "done",
        "after": "parameter/delay",
        "reads": ["term/item#facts/base"],
        "writes": ["term/item#facts/result"],
        "covers": ["failure", "silence", "flow/work#outcomes/wait/done"],
    },
    "Condition": {"uses": ["parameter/delay"], "reads": ["term/item#facts/base", "term/item#states/new"]},
    "Move": {"from": ["term/item#states/new"], "to": "term/item#states/done"},
    "Entry": {"id": "begin", "kind": "start", "source": "actor/owner", "to": "flow/work#steps/wait"},
    "Contract": {"runner": "verify", "inputs": ["flow/work"]},
    "Destination": {"step": "flow/work#steps/wait", "flow": "flow/worker", "actor": "actor/owner", "decision": "decision/policy"},
}


@pytest.mark.parametrize("shape,fields", [("common", COMMON), *SHAPES.items()])
def test_every_reference_declaration_has_a_traversal_witness(shape: str, fields: dict[str, str]) -> None:
    """ogy-nsps: A new reference field without fixture content fails here."""
    if shape == "common":
        shape = "area"
        data: dict[str, Value] = {"id": "shop", "kind": "area", "area": "shop", "because": ["pain/delay"]}
    else:
        data = WITNESSES.get(shape, {})
    declared = {key: form for key, form in fields.items() if isinstance(form, Reference)}
    assert all(isinstance(form, Reference) for form in fields.values() if reference_form(form) or form == "patches")
    records: list[dict[str, Value]] = [{key: value} for key, value in data.items()] if shape == "Destination" else [data]
    reached = [item for record in records for item in walk(Record(record), shape, "flow/work", "flow/work")]
    for key, form in declared.items():
        links = [link for _, link in reached if link.occurrence[0] == key]
        assert links, (shape, key)
        assert any(link.role == form.role for link in links), (shape, key, form.role)


def test_witness_guard_rejects_an_unexercised_reference(monkeypatch):
    monkeypatch.setitem(SHAPES["Step"], "unexercised", Reference("links"))
    with pytest.raises(AssertionError, match="unexercised"):
        test_every_reference_declaration_has_a_traversal_witness("Step", SHAPES["Step"])


def test_unclassified_reference_forms_are_refused(monkeypatch):
    monkeypatch.setitem(SHAPES["Step"], "unclassified", "links")
    with pytest.raises(AssertionError):
        test_every_reference_declaration_has_a_traversal_witness("Step", SHAPES["Step"])
    with pytest.raises(TypeError, match="needs a schema descriptor"):
        list(walk(Record({"unclassified": ["flow/work"]}), "Step", "flow/work", "flow/work"))


@pytest.mark.parametrize(
    "key,target", [("step", "flow/work#steps/wait"), ("flow", "flow/worker"), ("actor", "actor/owner"), ("decision", "decision/policy")]
)
def test_destination_variants_keep_targets_and_local_scope(key, target):
    links = list(walk(Record({key: target}), "Destination", "flow/work", "flow/work"))
    assert len(links) == 1
    link = links[0][1]
    assert link.target == target
    assert link.kinds == (target.split("/")[0],)
    assert link.parent == ("flow/work" if key == "step" else "")


@pytest.mark.parametrize(
    "kind,source,kinds,part",
    [
        ("start", "actor/owner", ("actor",), ""),
        ("interaction", "actor/owner", ("actor",), ""),
        ("event", "flow/work#outcomes/wait/done", ("flow", "term"), "outcomes|states"),
        ("event", "term/item#states/new", ("flow", "term"), "outcomes|states"),
        ("schedule", "parameter/delay", ("parameter",), ""),
    ],
)
def test_entry_source_variants_are_declared(kind, source, kinds, part):
    links = list(walk(Record({"kind": kind, "source": source}), "Entry", "flow/work", "flow/work"))
    assert len(links) == 1
    assert (links[0][1].kinds, links[0][1].part) == (kinds, part)
    descriptor = SHAPES["Entry"]["source"]
    assert isinstance(descriptor, Reference)
    assert descriptor.sources is not None
    assert set(descriptor.sources) == {"start", "interaction", "event", "schedule"}


def test_nested_patch_and_reviewed_references_preserve_roles():
    links = [link for _, link in walk(Record(WITNESSES["Option"]), "Option", "decision/policy", "decision/policy#options/keep")]
    assert {(link.role, link.target) for link in links} == {
        ("patch", "flow/work"),
        ("read", "term/item#facts/base"),
        ("write", "term/item#facts/result"),
        ("timer", "parameter/delay"),
        ("reference", "flow/work"),
    }
    timer = next(link for link in links if link.role == "timer")
    assert timer.occurrence == ("sets", "flow/work", "steps", "wait", "outcomes", "done", "after")
    reviewed = [link for _, link in walk(Record(WITNESSES["Obligation"]), "Obligation", "decision/policy", "decision/policy")]
    assert any(link.role == "timer" and link.kinds == KINDS for link in reviewed)


@pytest.mark.parametrize("shape", ["Outcome", "Obligation"])
def test_reference_literal_alternatives_are_not_edges(shape):
    form = SHAPES[shape]["covers" if shape == "Outcome" else "result"]
    assert isinstance(form, Reference)
    for literal in form.alternatives:
        key = "covers" if shape == "Outcome" else "result"
        value: Value = [literal] if form.multiple else literal
        assert not list(walk(Record({key: value}), shape, "flow/work", "flow/work"))


def test_reference_cardinality_is_shared_with_validation(monkeypatch):
    """Changing a descriptor's cardinality affects both validation and traversal."""
    descriptor = Reference("links:parameter")
    monkeypatch.setitem(SHAPES["Step"], "uses", descriptor)
    validate({"id": "wait", "uses": ["parameter/delay"]}, "Step")
    with pytest.raises(ValueError, match="expected links:parameter"):
        validate({"id": "wait", "uses": "parameter/delay"}, "Step")
    assert len(list(walk(Record({"uses": ["parameter/delay"]}), "Step", "flow/work", "flow/work"))) == 1
