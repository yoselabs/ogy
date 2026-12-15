"""`ogy kinds <kind>` with its guidance, and `ogy kinds --map`: the ontology on one screen."""

import asyncio
import textwrap
lazy from pathlib import Path

import any_yaml
import pytest
from tests.v1_fixtures import ogy

import ogy as ogy_package
from ogy import cli
from ogy.declared import group_problems, ungrouped
from ogy.kindmap import map_lines
from ogy.mcp_server import build
lazy from ogy.ontology import Ontology


def test_every_shipped_kind_says_how_to_decide(ontology: Ontology) -> None:
    short = {name: len((kind.guidance or "").split()) for name, kind in ontology.kinds.items()}
    assert [name for name, words in short.items() if not 0 < words <= 60] == []


def test_a_kind_prints_about_guidance_and_fields(repo: Path) -> None:
    code, lines = ogy(repo, "kinds", "actor")
    assert code == cli.OK and lines[0].startswith("actor: whoever") and lines[1].startswith("  guidance: Different permitted actions")
    assert "    nature: enum, one of human|ai|program, required" in lines


def test_the_map_is_one_line_per_kind_grouped_by_the_declared_groups(ontology: Ontology) -> None:
    """Decision software/ontology/decision/kind-groups, answered declared: every kind that stands on its own is in exactly one."""
    lines = map_lines(ontology)
    assert ungrouped(ontology.declared, ontology.kinds) == []
    named = {
        line.split(":")[0].split(" [")[0].strip().removesuffix("[]") for line in lines[1 : lines.index("rules:")] if line.startswith("  ")
    }
    assert named == set(ontology.kinds)
    assert [line.split(" (")[0] for line in lines if not line.startswith(" ")][1:] == [
        "why",
        "data",
        "flows",
        "build",
        "record",
        "rules:",
        "kinds, like and unlike:",
    ]
    assert (
        "  workflow [product and software]: satisfies->>rule !says schedule->quantity event->transition details->step "
        "!start->step realizes->>capability" in lines
    )
    assert "        effect[]: as above" in lines  # a part of several kinds is written out once
    assert "  attribute: exactly one of type, of" in lines
    assert "  case, choice, timeout: a row with an effect has a handler performing it" in lines
    needs = "  case, choice, dependency, enum, handler, interface, quantity, rule, setting, timeout, workaround: needs proof"
    assert needs in lines  # the map says which kinds
    assert "  entity: needs proof with a transition" in lines
    assert (
        "  handler: like a command or event handler: the code unit that performs a row's effects; unlike a UML operation, "
        "a signature on a class; an OpenAPI operation" in lines
    )
    assert 80 <= len(lines) <= 115


def test_the_map_is_a_flag_of_kinds(repo: Path) -> None:
    code, lines = ogy(repo, "kinds", "--map")
    assert code == cli.OK and lines[0].startswith("! required") and "rules:" in lines


def test_a_kind_in_two_groups_is_refused(ontology: Ontology) -> None:
    twice = ontology.declared.model_copy(update={"groups": {**ontology.declared.groups, "more": ontology.declared.groups["why"]}})
    assert group_problems(twice) == [
        "groups: pain is in why and more",
        "groups: goal is in why and more",
        "groups: capability is in why and more",
    ]


def example(lines: list[str]) -> tuple[str, object]:
    """The `Example (from <path>):` line's path and its snippet, parsed."""
    start = next(i for i, line in enumerate(lines) if line.startswith("Example (from "))
    snippet = textwrap.dedent("\n".join(lines[start + 1 :]))
    assert len(lines) - start - 1 <= 30, snippet
    return lines[start].removeprefix("Example (from ").removesuffix("):"), any_yaml.load(snippet)


@pytest.mark.parametrize(
    ("kind", "path", "shape"),
    [
        ("decision", "decision/", {"question": str, "options": dict, "proposal": dict}),
        ("workflow", "workflow/", {"says": str, "start": str, "steps": dict, "ends": dict}),
        ("step", "workflow/", {"steps": dict}),
        ("option", "decision/", {"question": str, "options": dict}),
    ],
)
def test_a_kind_ends_with_an_entry_of_it_from_the_reference_case(tmp_path: Path, kind: str, path: str, shape: dict[str, type]) -> None:
    """Decision product/inspection/decision/kind-example, answered in-kinds: the shape of an entry, from data shipped with
    ogy, so a repository just set up shows it too; a part is shown inside its owner."""
    cli.run(["--repo", str(tmp_path), "init"])
    code, lines = ogy(tmp_path, "kinds", kind)
    source, data = example(lines)
    assert code == cli.OK and source.startswith("tool-library/") and path in source
    assert isinstance(data, dict) and {name: type(data.get(name)) for name in shape} == shape
    parts = {"step": ("steps", "says"), "option": ("options", "label")}
    if kind in parts:
        key, field = parts[kind]
        assert all(field in part for part in data[key].values() if part is not None)
    if kind == "decision":
        option = next(iter(data["options"].values()))
        assert {"label", "sets"} <= set(option) and "chose" in data["proposal"]


def test_the_mcp_kinds_tool_shows_the_same_example(tmp_path: Path) -> None:
    cli.run(["--repo", str(tmp_path), "init"])
    result = asyncio.run(build().call_tool("kinds", {"repo": str(tmp_path), "rev": ".", "kind": "workflow"}))
    assert result.structured_content is not None
    output = result.structured_content["output"]
    assert "Example (from tool-library/" in output
    assert output == "\n".join(cli.run(["--repo", str(tmp_path), "--rev", ".", "kinds", "workflow"], agent=True)[1])


def test_another_ontology_prints_no_example(repo: Path) -> None:
    """The reference case is written in the shipped ontology; under any other one, even a copy of it, no example is printed."""
    copy = Path(ogy_package.__file__).parent / "ontologies" / "software"
    code, lines = ogy(repo, "--ontology", str(copy), "kinds", "decision")
    assert code == cli.OK and lines[0].startswith("decision:")
    assert not [line for line in lines if line.startswith("Example")]


def test_no_example_shows_what_only_ogy_writes(repo: Path, ontology: Ontology) -> None:
    """Answers, agreements and hashes are written by ogy alone: an agent that copies an example must not write them by hand."""
    shown = {kind: ogy(repo, "kinds", kind)[1] for kind in ontology.kinds}
    for kind, lines in shown.items():
        snippet = lines[next(i for i, line in enumerate(lines) if line.startswith("Example")) :]
        assert not [line for line in snippet if line.strip().startswith(("answers:", "agreed:", "decided_of:"))], kind
    assert shown["answer"][-1] == "Example: none; an answer is written only by ogy answer or ogy reply, never by put"
