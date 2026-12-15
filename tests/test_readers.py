"""`ogy kinds --readers`: what reads each field, from the kind files and the checks that read a field by name."""

from importlib.resources import files
lazy from pathlib import Path

from tests.v1_fixtures import declared, ogy

from ogy import cli
from ogy.ontology import Ontology, parse_kinds
from ogy.readers import readers


def test_the_shipped_fields_name_their_readers(ontology: Ontology) -> None:
    found = readers(ontology)
    assert {"flow", "requires", "links and impact", "fingerprint"} <= set(found[("step", "actor")])
    assert "settling" in found[("proposal", "chose")] and "exactly_one_of" in found[("attribute", "of")]
    assert "build input" in found[("dependency", "pin")]  # a handler that uses the dependency reads its pin (`input: {fields: [pin]}`)
    assert "build input" in found[("quantity", "unit")] and "build input" not in found[("dependency", "says")]
    assert found[("area", "unlike")] == ["links and impact"] and "check term-too-long" in found[("term", "says")]
    assert found[("decision", "context")] == ["check avoided-word"]  # a note: outside every fingerprint


def test_a_field_nothing_reads_is_listed(repo: Path) -> None:
    root = files("ogy").joinpath("ontologies", "software", "kinds")
    texts = {f"kinds/{item.name}": item.read_text() for item in root.iterdir()}
    texts["kinds/area.yml"] += "  colour: {note: true}\n"
    assert readers(parse_kinds(texts, declared()))[("area", "colour")] == []
    code, lines = ogy(repo, "kinds", "area", "--readers")
    assert code == cli.OK and "area.unlike: links and impact" in lines and lines[-2] == "read by nothing (0): none"


def test_a_path_steps_through_a_common_field() -> None:
    root = files("ogy").joinpath("ontologies", "software", "kinds")
    texts = {f"kinds/{item.name}": item.read_text() for item in root.iterdir()}
    texts["kinds/principle.yml"] += "  colour: {note: true}\n"
    need = '{path: [because, "=colour"], kinds: [principle], work: true, status: no-colour, error: "a colour"}'
    texts["kinds/area.yml"] += f"requires:\n  - {need}\n"
    found = readers(parse_kinds(texts, declared()))
    assert "requires" in found[("principle", "colour")]  # `because` is common: the path reaches principle through it
