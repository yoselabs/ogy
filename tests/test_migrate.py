"""`ogy migrate`: a kind file that renames or drops a field declares it, and the entries follow without going stale; a dropped
value comes back to the owner."""

from dataclasses import dataclass
from importlib.resources import files
from typing import override
lazy from pathlib import Path

import pytest
from tests.conftest import commit
from tests.v1_fixtures import address_of, dig, line_for

from ogy import built, ops, writes
from ogy.edit import Editor
from ogy.model import Problem, parse_address
from ogy.ontology import Ontology, OntologyError, packaged, parse_kinds
from ogy.receipts import Status
from ogy.status import Status as Status_
from ogy.target import Target

FEE, LEND, GO = "product/app/quantity/fee", "software/app/handler/lend", "product/app/workflow/borrow/step/ask/choice/go"
TIMEOUT, ASKED = "product/app/workflow/borrow/step/ask/timeout", "product/app/decision/fee"
DECISION = """\
question: How much is the fee?
options:
  two: {label: Two euros, sets: {product/app/quantity/fee: {is: 2, unit: EUR}}}
proposal: {chose: two, why: Small.}
"""
EFFECT = files("ogy").joinpath("ontologies", "software", "kinds", "effect.yml").read_text()
EFFECT_PAIRS = [line + "\n" for line in EFFECT.splitlines() if line.startswith(("requires:", "  - {", "  # "))]
CASE = files("ogy").joinpath("ontologies", "software", "kinds", "case.yml").read_text()
TELLS = next(line + "\n" for line in CASE.splitlines() if "program actor" in line)  # its path starts at effect.on
# quantity.unit becomes `per`, effect.on is dropped, answer.note becomes `hedge` (the paths and names that read them follow);
# a pair whose first text is empty appends the second to the file
CHANGES = {
    "quantity.yml": [("  unit: {required: true}", "  per: {required: true}"), ("", "renamed: {unit: per}\n")],
    "effect.yml": [
        ('  "on": {type: link, to: [transition, entity, attribute, actor, dependency], required: true, input: content}\n', ""),
        ("dropped: [value]", 'dropped: [value, "on"]'),
        *((line, "") for line in EFFECT_PAIRS),
    ],
    "answer.yml": [
        ("  note: {note: true, words_on_write: 25", "  hedge: {note: true, words_on_write: 25"),
        ("", "renamed: {note: hedge}\n"),
    ],
    "decision.yml": [("  note: note\n", "  note: hedge\n")],
    "timeout.yml": [("[is, unit]", "[is, per]"), (TELLS, "")],
    "workflow.yml": [("[is, unit]", "[is, per]")],
    "case.yml": [(TELLS, "")],
    "choice.yml": [(TELLS, "")],
}


def changed(changes: dict[str, list[tuple[str, str]]] = CHANGES) -> Ontology:
    root = files("ogy").joinpath("ontologies", "software", "kinds")
    texts = {}
    for item in root.iterdir():
        text = item.read_text()
        for old, new in changes.get(item.name, []):  # an empty `old` appends `new`
            assert old in text, (item.name, old)
            text = text.replace(old, new) if old else text + new
        texts[f"kinds/{item.name}"] = text
    return parse_kinds(texts, packaged().declared)


@dataclass(frozen=True)
class Changed(Target):
    """The repository read with the changed kinds, as a newer ogy would ship them."""

    @override
    def shipped(self) -> Ontology:
        return changed()


def fingerprint(target: Target, text: str) -> str:
    snapshot = target.read()[1]
    address = parse_address(text, snapshot.ontology)
    assert address is not None
    return snapshot.fingerprint(address)


def built_line(target: Target, text: str) -> built.Line:
    """The line a test run would write for the entry now."""
    return line_for(target.read()[1], text, target.repo)


@pytest.fixture
def before(repo: Path) -> str:
    """The fee and the operation agreed, the choice and the timeout built, and an answer with a note: committed."""
    target = Target(repo)
    (repo / "docs/kb/product/app/decision/fee.yml").parent.mkdir(parents=True, exist_ok=True)
    (repo / "docs/kb/product/app/decision/fee.yml").write_text(DECISION)
    ops.run_answer(target, ASKED, "two", "Two is fine", "ai:claude/1", note="for now")
    writes.agree(target, writes.said("Yes", "ai:claude/1", None), [FEE, LEND, GO])
    for text in (GO, TIMEOUT):
        built.stamp(repo / "docs/kb", target.read()[1].entries[address_of(text, target.kinds())].path, text, built_line(target, text))
    assert not ops.run_check(target).value
    return commit(repo, "before the kind change")


def test_a_kind_change_is_found_until_migrated(repo: Path, before: str) -> None:
    found = {(item.problem, str(item.address), item.detail) for item in ops.run_check(Changed(repo)).value}
    assert (Problem.NEEDS_MIGRATION, FEE, "unit is now per: run `ogy migrate`") in found
    assert (Problem.NEEDS_MIGRATION, GO, "effects: on was dropped from the kind: run `ogy migrate`") in found
    assert (Problem.NEEDS_MIGRATION, ASKED, "answers: note is now hedge: run `ogy migrate`") in found


def test_a_rename_keeps_agreements_and_built_lines_current(repo: Path, before: str) -> None:
    target = Changed(repo)
    done = ops.run_migrate(target).value
    assert f"renamed {FEE} unit to per" in done.lines()
    assert not ops.run_check(target).value
    fee = target.read()[1].entries[address_of(FEE, target.kinds())].fields
    assert fee["per"] == "EUR" and "unit" not in fee
    assert dig(fee, "agreed", "hash") == fingerprint(target, FEE)  # the owner's yes still holds
    work = {item.address: item.status for item in ops.run_work(target).value}
    assert FEE not in work and TIMEOUT not in work  # a rename is no work, and a place kind whose `src` names its place gets a baseline
    assert f"first built line of {FEE}: baseline, never checked against code" in done.lines()
    assert ops.run_migrate(target).value.lines() == ["nothing to migrate"]


def test_a_dropped_value_comes_back_to_the_owner(repo: Path, before: str) -> None:
    target = Changed(repo)
    lines = ops.run_migrate(target).value.lines()
    assert f"dropped {GO} effects.on (it held 'product/app/actor/member'): the owner sees this entry as changed" in lines
    entries = target.read()[1].entries
    go, lend = (entries[address_of(text, target.kinds())].fields for text in (GO, LEND))
    assert dig(go, "agreed", "hash") != fingerprint(target, GO)  # changed since the owner agreed
    assert dig(lend, "agreed", "hash") == fingerprint(target, LEND)  # a changed row it performs is no change of its meaning
    assert {item.address: item.status for item in ops.run_work(target).value}[GO] is Status.CHANGED


def test_the_base_is_read_migrated(repo: Path, before: str) -> None:
    target = Changed(repo)
    ops.run_migrate(target)
    commit(repo, "migrated")
    assert not ops.run_check(Changed(repo, rev="HEAD"), base=before).value  # no edited answer, no lost field


def test_a_rename_names_a_field_of_the_kind() -> None:
    with pytest.raises(OntologyError, match="renamed unit to units, which is no field"):
        changed({"quantity.yml": [("  unit: {required: true}", "  per: {required: true}"), ("", "renamed: {unit: units}\n")]})


def test_migrate_strips_the_old_deps_of_a_built_line_and_keeps_it_current(repo: Path, before: str) -> None:
    target = Target(repo)
    path = repo / "docs/kb/built" / target.read()[1].entries[address_of(GO, target.kinds())].path
    path.write_text(path.read_text().replace("sourced:", f"deps: {{{LEND}: aaaaaaaaaaaa}}, sourced:"))
    assert [(item.problem, item.path) for item in ops.run_check(target).value] == [
        (Problem.NEEDS_MIGRATION, f"built/{path.relative_to(repo / 'docs/kb/built')}")
    ]
    assert f"rewrote the built line of {GO}" in ops.run_migrate(target).value.lines()
    assert "deps" not in path.read_text()
    assert not ops.run_check(target).value
    assert GO not in {item.address for item in ops.run_work(target).value}


ASK = "product/app/workflow/borrow/step/ask"


def _old_stamp(repo: Path) -> None:
    """The step agreed as an ogy before rows were part of an agreement wrote it: the hash is its plain fingerprint."""
    target = Target(repo)
    snapshot = target.read()[1]
    at = parse_address(ASK, snapshot.ontology)
    assert at is not None
    stamp = {"at": "2026-11-19T18:00:00+01:00", "where": "ai:claude/1", "said": "Yes", "hash": snapshot.fingerprint(at)}
    Editor(repo, target.kb, target.kinds()).update(at, {"agreed": stamp})
    commit(repo, "agreed under the plain fingerprint")


def test_migrate_keeps_an_agreement_whose_rows_are_as_they_were_when_agreed(repo: Path) -> None:
    _old_stamp(repo)
    target = Target(repo)
    assert ops.run_show(target, ASK).value.status is Status_.CHANGED  # the agreement is computed another way now
    assert f"kept the agreement current: {ASK}" in ops.run_migrate(target).value.lines()
    assert ops.run_show(target, ASK).value.status is Status_.BY_YOU


def test_migrate_leaves_an_agreement_whose_rows_changed_since(repo: Path) -> None:
    _old_stamp(repo)
    flow = repo / "docs/kb/product/app/workflow/borrow.yml"
    flow.write_text(flow.read_text().replace("label: Borrow", "label: Take"))
    commit(repo, "a row changed after the yes")
    target = Target(repo)
    first = ops.run_migrate(target).value.lines()  # the carried entries get a baseline; the agreement is not touched
    assert first and all(line.startswith("first built line of ") for line in first), first
    assert ops.run_migrate(target).value.lines() == ["nothing to migrate"]
    assert ops.run_show(target, ASK).value.status is Status_.CHANGED  # back to the owner


ONE, MANY = "  actor: {type: link, to: [actor], input: content}", "  actor: {type: links, to: [actor], input: content}"
WIDE = {"step.yml": [(ONE, MANY), ("", "widened: [actor]\n")]}


@dataclass(frozen=True)
class Widened(Target):
    """The repository read with step.actor widened from one link to links, as workflow.realizes was (workflow-realizes-many)."""

    @override
    def shipped(self) -> Ontology:
        return changed(WIDE)


def test_a_widened_link_is_found_and_becomes_a_list_of_one(repo: Path, before: str) -> None:
    target = Widened(repo)
    step = GO.rsplit("/choice/", 1)[0]
    assert (Problem.NEEDS_MIGRATION, step, "actor was one link and is now a list: run `ogy migrate`") in {
        (item.problem, str(item.address), item.detail) for item in ops.run_check(target).value
    }
    assert f"renamed {step} actor to actor [product/app/actor/member]" in ops.run_migrate(target).value.lines()
    assert target.read()[1].entries[address_of(step, target.kinds())].fields["actor"] == ["product/app/actor/member"]
    assert not ops.run_check(target).value


def test_a_widened_field_is_a_links_field() -> None:
    with pytest.raises(OntologyError, match="widened actor, which is no links field"):
        changed({"step.yml": [("", "widened: [actor]\n")]})
