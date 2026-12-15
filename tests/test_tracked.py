"""How a kind file says its entries are tracked and what each link enters into the build hash (decisions
software/ontology/decision/which-kinds-need-proof, links-read-unless-reasoned and value-names-its-place): the declarations load,
a wrong one is a load problem, a missing one is work left under the kind file."""

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import override

import pytest
from pydantic import ValidationError
from tests.v1_fixtures import CODE, ogy, python

from ogy import ops
from ogy.check import check
from ogy.evidence import is_place
from ogy.kindinput import Input, Record, Track, Unread
from ogy.kindlint import problems
from ogy.kinds import FieldSpec, FieldType, Kind
from ogy.kindtracked import owed
from ogy.model import Problem
from ogy.ontology import Ontology, packaged
from ogy.paths import inputs
from ogy.receipts import Status
from ogy.snapshot import load
from ogy.source import WorktreeSource
from ogy.target import Target

KINDS = packaged().kinds


def swapped(name: str, **update: object) -> dict[str, Kind]:
    return {**KINDS, name: KINDS[name].model_copy(update=update)}


def lint(kinds: dict[str, Kind]) -> list[str]:
    return problems(kinds, packaged().declared)


def gaps(kinds: dict[str, Kind]) -> dict[str, str]:
    return dict(owed(kinds, packaged().declared))


def link(**update: object) -> FieldSpec:
    return FieldSpec(type=FieldType.LINK, to=("step",), **update)  # type: ignore[arg-type]


def test_a_kind_file_may_declare_how_its_entries_are_tracked() -> None:
    base = KINDS["enum"].model_dump()
    for tracked in ("proof", "place", "carried", "reason"):
        assert Kind.model_validate({**base, "tracked": tracked}).tracked is Track(tracked)
    assert Kind.model_validate({**base, "tracked": {"record": "builds nothing"}}).tracked == Record(record="builds nothing")
    with pytest.raises(ValidationError):
        Kind.model_validate({**base, "tracked": "sometimes"})
    with pytest.raises(ValidationError):
        Record(record="  ")  # a record kind says why in words


CLASSES = {  # decisions which-kinds-need-proof, value-names-its-place: how every packaged kind tracks its entries
    Track.PROOF: ("case", "choice", "entity", "interface", "rule", "timeout", "workaround"),
    Track.PLACE: ("dependency", "enum", "handler", "quantity", "setting"),
    Track.CARRIED: ("actor", "attribute", "effect", "end", "input", "state", "step", "transition", "workflow"),
    Track.REASON: ("capability", "goal", "pain"),
    "record": ("answer", "area", "decision", "option", "principle", "proposal", "term"),
}


def test_every_packaged_kind_says_how_it_is_tracked_and_what_its_links_read() -> None:
    assert lint(KINDS) == []
    assert gaps(KINDS) == {}  # no kind file owes a declaration: `ogy work` lists no `kind undeclared`
    declared = {(name, "record" if isinstance(kind.tracked, Record) else kind.tracked) for name, kind in KINDS.items()}
    assert declared == {(name, how) for how, names in CLASSES.items() for name in names}  # a change of class is a deliberate edit here
    assert all(KINDS[name].proves for how in (Track.PROOF, Track.PLACE) for name in CLASSES[how])
    assert not any(KINDS[name].proves for how in (Track.CARRIED, Track.REASON, "record") for name in CLASSES[how])


def test_a_kind_that_says_nothing_of_its_tracking_is_work_not_a_failure() -> None:
    undeclared = swapped("enum", tracked=None)
    assert lint(undeclared) == []  # a missing declaration is work, never a load problem
    assert "says nothing about how a change to it is noticed" in gaps(undeclared)["enum"]
    for tracked in (Track.PLACE, Record(record="a list of words")):
        assert "says nothing" not in gaps(swapped("enum", tracked=tracked)).get("enum", "")


@dataclass(frozen=True)
class Undeclared(Target):
    """The repository read with a kind file that does not say how its entries are tracked."""

    @override
    def shipped(self) -> Ontology:
        return Ontology({**KINDS, "enum": KINDS["enum"].model_copy(update={"tracked": None})}, packaged().declared)


def test_ogy_work_lists_the_undeclared_kind_under_its_kind_file(repo: Path) -> None:
    assert ("kinds/enum", Status.UNDECLARED) in {(item.address, item.status) for item in ops.run_work(Undeclared(repo)).value}
    assert not any(str(Status.UNDECLARED) in line for line in ogy(repo, "work")[1])  # the packaged kinds all declare themselves


def test_a_link_of_a_tracked_kind_states_its_input_and_none_gives_a_reason() -> None:
    def goal(**fields: FieldSpec) -> dict[str, Kind]:
        return swapped("goal", tracked=Track.REASON, followed_by=("<-realizes",), fields=fields)

    assert "a link with no input" in gaps(goal(serves=link()))["goal"]
    assert "input none needs a reason" in gaps(goal(serves=link(input=Input.NONE)))["goal"]
    for given in (Input.CONTENT, Unread(none="the next step carries its own rows")):
        assert "serves" not in gaps(goal(serves=link(input=given))).get("goal", "")
    with pytest.raises(ValidationError):
        Unread(none="")


def test_a_record_kind_has_links_nobody_reads_without_a_reason() -> None:
    assert "term" not in gaps(swapped("term", tracked=Record(record="words"), fields={"serves": link()}))


def test_an_unread_input_reads_nothing_and_sits_on_link_fields_only() -> None:
    ontology = packaged()
    case = ontology.kinds["case"]
    reasoned = case.model_copy(update={"fields": {**case.fields, "then": link(input=Unread(none="why"))}})
    paths = inputs(Ontology({**ontology.kinds, "case": reasoned}, ontology.declared), reasoned)
    assert not any("then" in path for path in paths)
    assert lint({**KINDS, "case": reasoned}) == []
    text = FieldSpec(input=Unread(none="why"))
    found = lint(swapped("enum", fields={"x": text}))
    assert any("only a link or expr field is an input" in item for item in found)


def test_a_part_may_read_its_parent() -> None:
    reading = swapped("case", input={**KINDS["case"].input, "^": Input.CONTENT})
    assert lint(reading) == []
    assert ("^", "=@fingerprint") in inputs(Ontology(reading, packaged().declared), reading["case"])
    assert any("only a part reads its parent" in item for item in lint(swapped("actor", input={"^": Input.CONTENT})))
    assert any("reads its parent's content" in item for item in lint(swapped("case", input={"^": Input.ADDRESS})))


def test_a_reason_kind_names_the_links_that_follow_from_it() -> None:
    assert "followed_by" in gaps(swapped("pain", tracked=Track.REASON, followed_by=()))["pain"]
    ok = swapped("pain", tracked=Track.REASON, followed_by=("<-because",))
    assert "followed_by" not in gaps(ok).get("pain", "") and lint(ok) == []
    for bad in ("because", "<-nothing"):
        found = lint(swapped("pain", tracked=Track.REASON, followed_by=(bad,)))
        assert any("names no link field that leads to pain" in item for item in found), bad
    assert any("followed_by belongs to a kind tracked as a reason" in item for item in lint(swapped("step", followed_by=("<-because",))))


def test_a_kind_that_needs_proof_is_not_carried_reason_or_record() -> None:
    assert any("needs proof, so it is tracked as proof or place" in item for item in lint(swapped("case", tracked=Track.CARRIED)))
    assert lint(swapped("case", tracked=Track.PROOF)) == []


def test_a_proof_item_may_be_a_place_in_code_on_a_place_kind_only(kb) -> None:
    placed = {**KINDS, "quantity": KINDS["quantity"].model_copy(update={"tracked": Track.PLACE, "needs_proof": True})}
    fee = "product/app/quantity/fee"

    def quantity(proof: str, kinds: dict[str, Kind]) -> set[tuple[Problem, str]]:
        entry = f"- {{id: fee, says: The fee., is: 2, unit: EUR, src: [code:app.py#lend], proof: {proof}}}\n"
        base = kb({"product/app/quantities.yml": entry, "app.py": CODE})
        loaded = load(base.source, Ontology(kinds, python().declared))
        wanted = {Problem.MISSING_PROOF, Problem.MISSING_CODE, Problem.BAD_SRC}
        return {(item.problem, str(item.address)) for item in check(loaded, base.source) if item.problem in wanted}

    assert quantity("[code:app.py#lend]", placed) == set()
    assert (Problem.MISSING_CODE, fee) in quantity("[code:app.py#gone]", placed)
    assert (Problem.MISSING_CODE, fee) in quantity("[code:none.py#lend]", placed)
    assert (Problem.BAD_SRC, fee) in quantity("[code:app.py]", placed)
    assert (Problem.MISSING_PROOF, fee) in quantity("[nothing:app.py#lend]", placed)
    proved = {**KINDS, "quantity": KINDS["quantity"].model_copy(update={"tracked": Track.PROOF})}
    assert (Problem.MISSING_PROOF, fee) in quantity("[code:app.py#lend]", proved)  # a kind not tracked as place takes none


def test_a_kind_tracked_as_proof_or_place_needs_proof() -> None:
    for tracked in (Track.PROOF, Track.PLACE):
        assert any("its entries need proof" in item for item in lint(swapped("quantity", tracked=tracked, needs_proof=False)))
        assert lint(swapped("quantity", tracked=tracked, needs_proof=True)) == []


def test_any_cycle_through_a_parent_read_is_refused_but_a_read_by_address_is_not() -> None:
    row = {"input": {"^": Input.CONTENT}}
    assert any("reads its content back" in item for item in lint(swapped("attribute", **row)))  # entity reads attribute whole
    by_address = {"input": {**KINDS["entity"].input, "attribute": Input.ADDRESS}}
    ok = {**swapped("entity", **by_address), "attribute": KINDS["attribute"].model_copy(update=row)}
    assert lint(ok) == []
    # a longer cycle: the step reads its rows whole, a row reads its step (decision links-read-unless-reasoned)
    step = KINDS["step"].model_copy(update={"input": {"choice": Input.CONTENT}})
    cycle = {**KINDS, "step": step, "choice": KINDS["choice"].model_copy(update=row)}
    assert any("reads its content back" in item for item in lint(cycle))
    # the longest, through a middle part: the workflow reads its steps, a step reads its workflow
    flow = {
        **KINDS,
        "workflow": KINDS["workflow"].model_copy(update={"input": {"step": Input.CONTENT}}),
        "step": KINDS["step"].model_copy(update=row),
    }
    assert any("reads its content back" in item for item in lint(flow))


def test_the_scheme_of_a_place_is_one_that_reads_a_symbol() -> None:
    schemes = python().declared.evidence
    assert is_place("code:app.py#lend", schemes)
    assert not is_place("doc:abcdef1:docs/a.md#top", schemes)
    assert not is_place("tests/test_a.py::test_a", schemes)


def test_a_none_with_a_reason_loads_from_the_kind_file_at_field_and_kind_level() -> None:
    base = KINDS["case"].model_dump(mode="json")
    field = {**base["fields"]["then"], "input": {"none": "the next step carries its own rows"}}
    kind = Kind.model_validate(
        {**base, "fields": {**base["fields"], "then": field}, "input": {"because": {"none": "a reason is read by a mind"}}}
    )
    assert kind.fields["then"].input == Unread(none="the next step carries its own rows")
    assert kind.input["because"] == Unread(none="a reason is read by a mind")
    assert lint({**KINDS, "case": kind}) == []
    assert not any(
        path[-2:] == ("because", "=@fingerprint") for path in inputs(Ontology({**KINDS, "case": kind}, packaged().declared), kind)
    )
    with pytest.raises(ValidationError):
        Kind.model_validate({**base, "input": {"because": {"none": ""}}})
    assert any(
        "whole (content) or by address" in item
        for item in lint(swapped("entity", input={**KINDS["entity"].input, "attribute": Unread(none="why")}))
    )


TOOLS = Path(__file__).parent / "fixtures" / "tool-library"
FLOW = "product/lending/workflow/borrow"
STEP, ROW = f"{FLOW}/step/standing", f"{FLOW}/step/standing/case/owes"


def test_a_part_that_reads_its_parent_moves_with_it(tmp_path: Path) -> None:
    """A row reads its step and a step its workflow: a change reaches the row, whatever is asked first; a part is never read
    back by the parent it reads (that cycle is refused, and the build hash would cut it in an order that changes the answer)."""
    reading = {**swapped("case", input={"^": Input.CONTENT}), "step": KINDS["step"].model_copy(update={"input": {"^": Input.CONTENT}})}
    assert lint(reading) == []
    entity = {**swapped("attribute", input={"^": Input.CONTENT})}
    assert any("reads its content back" in item for item in lint(entity))

    def hashes(root: Path, order: tuple[str, ...]) -> dict[str, str]:
        snapshot = load(WorktreeSource(root, "docs/kb"), Ontology(reading, python().declared))
        return {text: snapshot.build_hash(snapshot.resolve(text)) for text in order}  # type: ignore[arg-type]

    shutil.copytree(TOOLS, tmp_path / "step")
    shutil.copytree(TOOLS, tmp_path / "flow")
    edits = {"step": ("Only a member who owes", "Only a member that owes"), "flow": ("A member borrows a tool.", "A member borrows tools.")}
    for name, (old, new) in edits.items():
        file = tmp_path / name / "docs/kb/product/lending/workflow/borrow.yml"
        file.write_text(file.read_text().replace(old, new, 1))
    here = hashes(TOOLS, (FLOW, STEP, ROW))
    assert here == hashes(TOOLS, (ROW, STEP, FLOW))
    step, flow = hashes(tmp_path / "step", (FLOW, STEP, ROW)), hashes(tmp_path / "flow", (FLOW, STEP, ROW))
    assert step[ROW] != here[ROW] and step[STEP] != here[STEP] and step[FLOW] == here[FLOW]  # the step's sentence reaches its row
    assert flow[ROW] != here[ROW] and flow[STEP] != here[STEP]  # the workflow's reaches its step and, through it, the row
